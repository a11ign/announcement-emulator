# Focus moves on heavy pages: where the DOM node is lost (A11-662)

The ticket reported that on the `banner` project's five pages most focus moves reached the predictor with no `backendNodeId` (2 of 49 on nidirect, 3 of 63 on caselaw, 13 of 151 on Sheffield, 2 of 34 on mygov.scot, 81 of 118 on TfL). Its cause was not established.

**These are moves with a DOM node, and not agreement figures.** No NVDA string is claimed here.

## What changed

- `Resolution` (`runtime/cdp.py`) puts two fields on each `focusin`, kept by `AE_RECORD`: `resolveMs` (milliseconds from the question to each answer that came before the event was told: `element`, `root`, `node`, `ax`, `subtree`, `relatives`, `described`) and `readInFlight` (this page's tree was being read when the question was asked). The report is not changed.
- **F1.** When the wait (`WAIT`, 1.5 s) ends with the browser's DOM node answered but its role and name not, the move is told with the node (`resolution` `node`). It was told as the page sent it before. And once an event is told, no answer writes to it: before, an `ax` answer after the timer set the node on an event already handed on, so what the predictor and the recording saw depended on timing (the race A11-659's review left open). A late answer still lets the browser's objects go.
- `count_nodes.py` reads recordings: per page, moves with and without a node, by `resolution`; for `timeout` moves, how many had a read running, which stages had answered, and the median and 90th percentile of each stage's time.

## The read

Sample suite's `banner` project (`banner-setup` first), 2 workers, `AE_RECORD`, one run after another, on a copy of the runtime bundle with `middleware/runtime` replaced: `main` (`e6ac2c3`) for before, this branch for after. Playwright 1.64.1, Chromium 1228-1259 headless shell as the suite picks it. Before and after: two runs each on a calm host (16 cores), and one pair with 14 busy loops (`nice 19`) on the host, to slow the browser. Counts: `counts.json`. Recordings and reports are not committed (third-party pages).

```
cd <sample suite with the packed package installed>
ANNOUNCEMENT_EMULATOR_BUNDLE=<bundle copy> AE_RECORD=<file> npx playwright test --project=banner --workers=2
python3 count_nodes.py <file> <file-2>
```

Each of the 2 workers' runtimes writes a recording of its own (A11-1099): `<file>`, and one with `-2` before its extension. Both are counted.

Moves with a DOM node, of all moves:

| page | ticket | before, run 1 | before, run 2 | after, run 1 | after, run 2 | before, loaded | after, loaded |
| --- | --- | --- | --- | --- | --- | --- | --- |
| nidirect | 2 of 49 | 150 of 150 | 150 of 150 | 149 of 150 | 150 of 150 | 150 of 150 | 150 of 150 |
| caselaw | 3 of 63 | 151 of 151 | 151 of 151 | 151 of 151 | 151 of 151 | 151 of 151 | 151 of 151 |
| Sheffield | 13 of 151 | 151 of 152 | 151 of 152 | 152 of 152 | 152 of 152 | 152 of 152 | 152 of 152 |
| mygov.scot | 2 of 34 | 149 of 149 | 149 of 149 | 149 of 149 | 149 of 149 | 149 of 149 | 149 of 149 |
| TfL | 81 of 118 | 151 of 151 | 151 of 151 | 151 of 151 | 151 of 151 | 150 of 151 | 151 of 151 |

The ticket's figures predate A11-597, A11-613, A11-659, A11-660 and A11-663 and are given for context only.

## What it shows

- **The loss did not recur on today's `main` on this host.** In 30 page reads (6 runs of 5 pages) 1 move of about 4,500 had no node because it timed out (TfL, loaded, before); the others without one were `closed` (the page went first: nidirect once, Sheffield twice, as the walk ended). The cause the ticket looked for is therefore **not established by this read**, and it is not shown to be gone: the five fixes that merged since the ticket was written are the likelier reason, and the host's speed may be another.
- **The one `timeout` (before, loaded)** had no stage answered and no read running: the page's own main thread. That is F3's case, and it is not fixed here (below).
- **F1's live effect is unmeasured**: no timeout with a node answered came up, so only the unit tests (`runtime/test_resolution_wait.py`) show it.
- **A read is often running when a move is asked** (`readInFlight`: 557 of 753 moves in after run 1) and the browser still answers in time: median 8 to 13 ms for the node and for the role and name; the slowest answer was 462 ms on a calm host and 840 ms loaded, under the 1.5 s wait. F2's rule (at least half of the `timeout` moves had a read running) is not met, so **F2 is not made**.
- **F4 (`no-element`, `failed`)**: none seen. `closed`: 3 moves in 6 runs, all at a walk's end.

## Follow-ups

- `fix(middleware): a focus move whose Resolution is still waiting is not guessed by name before its node arrives` (`predict.py`'s `answer_focus`): the only lever left for a page whose own main thread is busy. It changes the timing of every move.
- `middleware/docs/usage.md`: if it lists the fields an event carries, add `resolveMs` and `readInFlight`.
