# A11-1037: the boxes had said level 1 before the scored stop

Counts, places and kinds only (ADR 0047). Raw captures of fleet jobs `fj-20261222T130235Z-32be47`,
`fj-20261222T130755Z-01fa9a` and `fj-20261222T130756Z-20bb62` (2026-12-22, NVDA 2026.3.2). Times are UTC. A stop is
counted from 0. No code that predicts changes, and no page was replayed.

## NVDA's rule

`speech.py`, `getPropertiesSpeech`: a list item's (or tree item's) level is said first when it is not
`oldTreeLevel`, and `oldTreeLevel` is set only then. Only the speech of an object passes the role that the rule asks
for, as NVDA+Tab's report does. The speech of page text (`getControlFieldSpeech`) asks for the level with no role, so
it puts it last and sets nothing. Foresay runs the same rule. So a box that says it last had already said level 1
first, in an NVDA still running.

## The six pages

Each was captured twice, on two boxes, and each pair agrees.

| page | first stop with a level | box says it | what had said level 1 before |
|---|---|---|---|
| 18101 | 12 | first | nothing in that NVDA session |
| 18513 | 46 | first | nothing in that NVDA session |
| 18506 | 6 | last | the same capture: the worker's `focusContext` probe |
| 18514 | 4 | last | the same capture: the `focusContext` probe; and an earlier capture in the same NVDA |
| 18662 | 1 | last | the same capture: the `focusContext` probe |
| 18160 | 24 | last | an earlier capture in the same NVDA: 18101 |

| page | boxes and the time each capture finished | captures on that NVDA, this one among them |
|---|---|---|
| 18101 | a11y-worker-7 13:13:17, a11y-worker-8 13:08:12 | 2; a new NVDA |
| 18513 | a11y-worker-15 14:51:46, a11y-worker-16 14:44:07 | 4, 3 |
| 18506 | a11y-worker-6 14:51:33, a11y-worker-7 14:51:57 | 5, 5 |
| 18514 | a11y-worker-7 14:57:32, a11y-worker-8 14:50:59 | 6, 19 |
| 18662 | a11y-worker-9 15:15:51, a11y-worker-10 15:08:54 | 8, 7 |
| 18160 | a11y-worker-7 14:07:05, a11y-worker-8 14:11:44 | 12, 11 |

The counts are the `captures` of each record's `nvdaStart` event, and 1 for the NVDA that 18101 started on
a11y-worker-8.

**18506, 18514, 18662: the same capture (the ticket's candidate 2).** `probeFocusContext` in the worker
(`capture-probes.ts`, `FOCUS_CONTEXT_STOPS = 8`) runs before the walk that is scored. It presses Tab up to 8 times
from the start of the document and asks NVDA to report the focus after each. All six captures record 8 stops there,
and these pages' first level stops (6, 4, 1) are within them. That the probe said level 1 first is inferred from its
code and the stop's number: the record keeps only the last of its 8 reports. On 18662 that report is a list item with
its level last, so the level had been said by then. No focus report of an earlier capture in the NVDA sessions of
18506 and 18662 has a list item's level. The probe does not reach stops 12, 46 and 24. A reload before the walk does
not clear it, as NVDA is the same.

**18160: an earlier capture (candidate 3).** The worker keeps one NVDA for up to 25 captures
(`MAX_CAPTURES_PER_NVDA`, `capture-setup.ts`). Both boxes read 18101 before 18160 in the same NVDA, so the two
captures agree by the order of the queue.

**The Tab's own speech (candidate 1) is not the cause.** It comes before the NVDA+Tab report at every stop, on 18101
and 18513 too, and there the report still says the level first. The walk records the report only, so the Tab's own
words are not in these captures.

## The check

`level_history.py` makes the first table's place for all 12 captures from the raw records:

```bash
J="$(mktemp -d)"
for j in fj-20261222T130235Z-32be47 fj-20261222T130755Z-01fa9a fj-20261222T130756Z-20bb62; do fleet job fetch "$j" --to "$J"; done
python3 -I middleware/results/dev-loop/a11-1037/level_history.py "$J"
```

It printed `12 as expected, 0 not`. These 12 are every capture of the three jobs with a list item with a level in
its walk. With the `focusContext` branch taken out, the captures of 18506 and 18662 do not fit; with the
earlier-capture branch taken out, those of 18160 do not. `test_level_history.py` holds the script's rule over
made-up jobs; CI does not run it. The script counts focus reports only (the walk, the probe's `control` and
`nextFocusAfter`), as the speech of page text sets nothing.

## What stays a miss

Foresay says the level first on these, and that is right for a test's own walk: a user's test has not tabbed 8 stops
first, nor read another page in the same NVDA. So these stay misses, 8 units over the two builds, and need no new
ticket:

| page | stop |
|---|---|
| 18160 | 24 |
| 18506 | 6 |
| 18514 | 4 |
| 18662 | 1 |
