# Milestone 3: Playwright as an add-on (A11-1208)

[decision.md](decision.md) is the decision, [map.md](map.md) the dependency map.

## Checklist

- [x] Step 1: the seams between core and the Playwright files, with nothing moved.
- [x] Step 2: the reporter runs on the public session (`observeWorker`).
- [x] Step 3: the move into `@a11ign/foresay-playwright`.
- [x] Step 4: the facade for old imports, both ways of use, and the release tooling.

## What a Playwright run does differently since step 2

What is attached is the same. These are not:

- The engine is given one argument more, `--tell-pages`. It adds no record.
- A runtime bundle from before protocol 1, set by hand in `ANNOUNCEMENT_EMULATOR_BUNDLE`, is refused, and the report says why. It ran before.
- The engine is in a process group of its own, so Ctrl+C in a terminal no longer reaches it. Before, an interrupted run said the runtime "did not reach the end of the run (the runtime exited SIGINT)" and attached no speech. Now the reporter drains the engine, and the interrupted tests have their speech.
- An engine that a signal kills before it is ready is said to have exited with that signal, where it was said to have exited `null`.
- A line of the engine's that is no message is written in `runtime-<n>.log`. Before, it was passed over.
- An engine that cannot be started at all (its log cannot be opened, say) fails no run: the report says why. Before, the reporter threw as the run began.
- An engine that does not end 3 s after it is told to is killed with what it started.

## What moved in step 3, and what a team does differently

The files are in `foresay-playwright/src/`, and nothing they do changed: the made-up records of `public-surface.test.ts` give the report values held before.

- `withAnnouncements`, `readListsAsNvda` and `./reporter` are the add-on's. The later line of `@a11ign/foresay` does not give them, and an import of them fails by name; the earlier line (step 4) does.
- `foresay test` runs the add-on's `test` where the add-on resolves from the folder of the config it is given or from the working directory, and says what to install where it does not.
- `foresay doctor` says core's checks alone. Where the add-on and Playwright are installed a missing browser fails nothing, and the last line names `foresay-playwright doctor`.

Rollback: revert step 3's pull request; nothing is published.

## Check it

```bash
cd middleware && pnpm exec rstest run src/session src/public-surface.test.ts src/package-files.test.ts src/cli.test.ts src/core-package.test.ts
cd ../foresay-playwright && pnpm exec rstest run
```

## Figures, before and after

Linux x64, 16 cores shared with other work, Chromium 161.0.8219.4, NVDA 2026.3.2, on 2027-01-01. "Before" is the reporter's runtime at `8accd455` and "after" the worker's session, over one bundle layout, one page in a browser Playwright launches; medians of 5 runs in each of two sets, taken in turn.

| Figure | Before | After |
|---|---|---|
| Engine boot | 366 and 328 ms | 322 and 344 ms |
| First prediction, from starting the engine and the browser together | 578 and 525 ms | 502 and 527 ms |
| Memory at rest, the engine and its processes (PSS) | 109 MiB | 109 MiB |
| Drain | 251 ms | 251 ms |

In the sample suite (2 workers, without the `field` project) the drain at the end took 88 and 72 s before and 46 s after: it is the engine's queue, which moves with the load.

## The sample suite

The made-up records of `public-surface.test.ts` give a report with the same values as before, apart from times.

On a real browser, two runs before and one after, 144 passed and 3 skipped in each. The two runs before differ in 19 of 147 tests. Of the other 128, 6 differed in the run after. Those and the further tests that differed were then read again, 6 more times on each side (and two of them 15 times): their speech, sweeps and reasons for a sweep's end change from run to run on both sides. Two things were seen after and not before, and may be chance:

- `misses/open-dialog`: the dialog's sweep came before the load's in 2 of 22 runs after, and in none of 23 before.
- Single sentences of speech in `fields`, `dialog`, `focus-invisible` and `placeholder-cleared-late` appeared or were missing in a few runs of tests whose speech differs between runs of one commit.

## A killed Playwright leaves no engine

Both on 2027-01-02, Linux x64, with the full layout of this branch.

- `middleware/runtime/test_a11_871_runtime_ends.py`, the test of a killed run (A11-871), with `EMU_DOWNLOADS` at the layout: 11 of 11 pass, none skipped. It runs the real runtime, its sweeper and its readers, and stands in for the parent and the browser.
- The real run of A11-871, from the packed package: the sample suite's `fixtures` project on 2 workers, `kill -9` of Playwright's main process in the middle. Before: 2 runtimes, 2 sweepers, 4 readers. 5 s after: none.

## What step 4 added

The changed packages: `@a11ign/foresay-playwright` (the `./facade` subpath), the new facade `foresay-playwright/facade/` (the earlier version line of `@a11ign/foresay`), and `@a11ign/foresay` (two lines of its command's help, and its user pages).

Commands run, on Linux x64:

```bash
cd middleware && pnpm run typecheck && pnpm run lint
cd ../foresay-playwright && pnpm run typecheck && pnpm run lint && pnpm exec rstest run
python3 -m unittest discover -s middleware/ci-plan -t middleware/ci-plan -p 'test_*.py'
middleware/bundle/build.sh linux-x64 <lean> && middleware/core-check/two-ways-check.sh <lean> <log>
```

The last one passed for the old way with npm and with pnpm, and for the new way with npm.

## Exceptions

Beside the ones in [facade.md](facade.md):

- A project on the earlier line gets `@playwright/test` installed even where it used `open` alone, and its type declarations need Playwright's.
- The earlier line's `doctor`, `install` and reports name the later line's version.
- `release.yml` publishes one folder. Until it publishes the add-on and the facade too, `plan` fails where Foresay is not private.

## Not run

macOS and Windows. Linux arm64. The new way with pnpm. No release was made and nothing was published.

## Rollback

Each step is one pull request, and they are reverted newest first. Reverting step 2 puts the reporter back on its own class for the runtime; the session keeps nothing the SDK depends on from it.
