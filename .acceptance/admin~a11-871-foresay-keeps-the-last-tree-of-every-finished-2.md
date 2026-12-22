Closes A11-871

Ticket: https://linear.app/a11ign/issue/A11-871/foresay-keeps-the-last-tree-of-every-finished-page-until-the-browser
Worked against the ticket as updated 2026-12-22T22:44:16.835Z
Step 2 of 2 (step 1: #248).

## What changed
The end of its input is all that a process of the runtime's hears of a parent that was killed. Only the runtime's main loop acted on it, so a drain waiting for a sweep ran on, and so did a sweeper in a sweep or a reader in a read whose runtime had gone.

- `sweeper.read_input` reads stdin on a thread of its own and, once it ends, ends the process after a wait (`leave`, so NVDA's configuration directory is still removed): 2 s for the runtime (`END_WAIT`), 1 s for the sweeper and readers (`CHILD_END_WAIT`).
- A line the kill cut short ends the input the same way. Before, the reading thread raised and nothing ever told the process to quit.
- The test helpers that quit a runtime (`test_main.end`, `test_event_time.through_the_runtime`) now leave its input open until it has exited, as the middleware does. Closing it would start the clock, and a hang on quit would then pass as exit 0.

## Verification
New file `middleware/runtime/test_a11_871_runtime_ends.py`. Run against `origin/main`'s runtime, 8 of its 11 tests do not pass.

| Behaviour | Assertion | Base |
| --- | --- | --- |
| Runtime in a drain with a sweep out is gone in 5 s, with its sweeper and readers | `test_a_runtime_in_a_drain_with_a_sweep_out_ends`, `test_a_runtime_in_a_drain_ends` | fail |
| NVDA's configuration directory is removed | `nvda-cfg-*` check in `kill_and_check` (all four parent-kill cases); `ended` check in the stand-in sweeper test | the stand-in test fails |
| A runtime killed mid-sweep leaves no sweeper or reader | `test_a_runtime_that_is_killed_in_the_middle_of_a_sweep_leaves_no_process`, `test_a_sweeper_in_the_middle_of_a_sweep_ends_...` | fail |
| A reader killed off mid-read ends | `test_a_reader_in_the_middle_of_a_read_ends` | fail |
| A line cut short ends the runtime and a reader | `AnInputThatIsCutShort` | fail |
| Idle, booting and mid-sweep runtimes end (kept) | the other three parent-kill cases | pass |
| The two waits fit in 5 s | `TheWaits` | error (no constants) |

With NVDA's source (`EMU_DOWNLOADS`), on the host: the whole runtime suite (78 modules) passed with the runtime change and no skips; after the new test file and the helper edits, the new file, `test_main`, `test_event_time`, `test_replay_clock`, `test_sweeper`, `test_page_reader`, `test_import_trace` and `test_fast_close` passed.

**Real run** (the plan asks for it): full layout built from this branch, sample suite `--project=fixtures`, `kill -9` of Playwright's main process mid-run:

```
before kill -9: {'main.py': 2, 'sweeper.py': 2, 'page_reader.py': 4}
5 s after kill -9 of Playwright main: 0 left {}
```

The same run with `origin/main`'s three runtime files also left 0, so this shows the path works and does not show the fix. A real run killed during the drain was not tried. macOS is unchecked.

## Behaviour to know about
- A script that pipes commands into `main.py` or `sweeper.py` and closes the pipe is now cut off after 2 s or 1 s instead of being answered. No caller in the repository does this (`runtime.ts` sends `quit` and leaves stdin open).

## Reviews
- A subagent that had not seen the reasoning reviewed the diff for behaviour changes. It found the test helpers problem above (fixed). Left as is: the cut-off of hand-piped input (asked for), and narrow races between the timer and an exit that is already under way (only when stdin is closed during a normal shutdown).
- The Clean Code review ran on the diff. One change: a one-use test helper was inlined.
- No design check: unattended worker, no design tool access.

## Decisions made without a person
From the plan:
- Technical: a test's end is heard as its pages' close, not sent as a message by the reporter, which could arrive after the next test has begun.
- Product: a page that outlives its test (opened in `beforeAll`, or in a context never closed) is kept until it closes or the browser goes.
- Technical: the release of a closed page waits for an idle moment, so a tree still in flight is not taken for a new document.
- Technical: `endedBy` stays `quiet` for a page that closed, as a new value would change what the agreement measure reads.
- Technical: the waits are 2 s for the runtime and 1 s for its children, together under the 5 s asked for.
- Technical: the readers are covered too, though the Decision names the runtime and its sweepers.
- Technical: a thread on stdin, not Linux's parent-death signal, as the package also runs on macOS.
- Technical: no ADR.
- Technical: `middleware/docs/maintainers.md` is not edited (held by A11-836).
- Technical: a `patch` changeset for `@a11ign/foresay`.

Made in this step:
- Technical: a cut-short line ends the process, because a kill can leave one.
- Technical: a process ended by the clock exits 0, as `leave` already did for SIGTERM.

Outside-Region: middleware/runtime/test_main.py — its quit helper closed stdin, which now starts the clock and would hide a hang
Outside-Region: middleware/runtime/test_event_time.py — the same, where the exit code is asserted
Outside-Region: .changeset/a-killed-run-leaves-no-process.md — the changeset
Outside-Region: .acceptance/admin~a11-871-foresay-keeps-the-last-tree-of-every-finished-2.md — the acceptance file for this step

Acceptance:

```bash
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_871_runtime_ends.py' -k AProcessWhoseParentIsKilled -k AnInputThatIsCutShort -k TheWaits -v
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_sweeper.py'
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_page_reader.py'
```
