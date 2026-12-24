# A11-945: a runtime reads its own worker's browser and no other

## The cause, reproduced

The ticket's description, with one correction: the second Chromium does not go on without a port. **It takes the same port number on `[::1]`**, and the runtime asked only `127.0.0.1`.

Two browsers launched by Playwright with one `--remote-debugging-port`, pages titled `PAGE-A` and `PAGE-B` (Chromium 160.0.8195.19, on `agents`):

```
127.0.0.1:25327 answers with the page [ 'PAGE-A' ]
[::1]:25327 answers with the page [ 'PAGE-B' ]
```

## Red on `main`

`main` (dca296b), two browsers given one port and one `cdp.Cdp(port)` for each run, both connected before the pages were opened:

```
run A, port 50633: its runtime hears [] (its own page is PAGE-A)
run B, port 50633: its runtime hears ['PAGE-A'] (its own page is PAGE-B)
```

Run B was told run A's page, and nothing said so.

## Green on the branch

`runtime/test_a11_945_two_runs.py` (real Chromium, two browsers side by side with `launch.ts`'s own arguments): each runtime hears only its own page, and a runtime whose browser is not there hears nothing. The `sample-suite` CI job runs it.

The runtime's line for the other run's browser:

```
foresay: the browser at 127.0.0.1:37769 is not this worker's and is not read: its launch does not carry this runtime's mark
```

## The collector port

It had the same gap. Nothing in a run posts to it (the page's listener speaks through a DevTools binding), so the middleware no longer starts one.

## Startup is not slower

`fixtures` project of the sample suite with the runtime attached, on `agents`, `main` and the branch alternating, 5 runs each, 2 workers: `treeSourceUpAfterFirstTestStartedMs`, one value per worker per run.

| | values (ms) | median |
|---|---|---|
| `main` (dca296b) | 119, 116, 87, 109, 70, 81, 110, 123, 162, 164 | 113.0 |
| branch | 134, 137, 123, 111, 125, 128, 112, 106, 111, 102 | 117.5 |

The branch is 4.5 ms above `main`; the bar is 50 ms. All 41 tests passed in every run and none had an unreached browser. The tests with no predicted speech are short ones that vary from run to run on both sides.

Two earlier series measured a fault of the branch, since fixed: the pause between two looks grew with the time the whole look took, the question to the other worker's browser included, and one worker of a run was then 300 to 574 ms late (`test_own_browser.py`, `test_a_browser_that_is_slow_to_be_refused_does_not_make_the_next_look_late`).
