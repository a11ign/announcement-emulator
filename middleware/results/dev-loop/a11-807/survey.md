# A11-807: page readings with many stops and few utterances, in the saved readings

The ticket's item 5: search the saved readings of the development set and exams 3 to 5 for the shape of page 18626 in exam 5 (a walk of many stops, almost nothing predicted), and list what is found. Counts, ports and builds only; no page's speech is kept here (ADR 0047). Nothing was written in exam 5's folders.

## Result

**22 page readings of 14,515 have the shape: 0.15%** (the development set and exams 3 to 5). 18 are build 160 and 4 are build 159; 17 passed their test and 5 failed it. They are 12 pages and 3 macOS readings of live sites, which have no port. In exam 5 **only page 18626 in build 160** has it, and build 159 has none. Exams 3 and 4 have none, Linux or macOS.

| Set | Reports read | Page readings | With the shape |
|---|---|---|---|
| Development set (every pass under `dev-loop/readings`, but `pass-9`) | 199 | 14,187 | 21 |
| Exam 5 (`production-exam-5/readings/frozen`, both builds) | 2 | 76 | 1 (18626, build 160) |
| Exam 4 (frozen and macOS, both builds) | 4 | 108 | 0 |
| Exam 3 (frozen and macOS, both builds) | 4 | 96 | 0 |
| Exam 3, the steady re-read (frozen, both builds) | 2 | 48 | 0 |
| Exams 1 and 2, outside the ticket's sets (read for the plan's older cases) | 12 | 348 | 1 (18331, build 159, passed) |

The rule is `agreement/silent_readings.py`: a reading is listed when its walk has 10 or more distinct stops and its `focus` utterances plus the focus moves in `lostEvents` are under half of them. The distinct stops are the walk's moves. A first run that counted the walk's 160 Tab presses listed 638 readings, nearly all of them a page whose focus goes round 13 to 25 elements and is told once for each (page 18140 in build 160: 160 Tabs over 13 elements, 14 told, a whole reading). The page's moves, and not the walk's length, are what a reading should be told for.

## The readings

```
cd ~/.local/share/a11ign
python3 -I <repo>/middleware/agreement/silent_readings.py <the reports below>
```

Reports: `dev-loop/readings/*/*/report.json` but `pass-9` (its runtimes were killed at the memory cap and the reading was thrown away), `production-exam-3/readings/{frozen,macos}/*`, `production-exam-3-steady/readings/frozen/*`, `production-exam-4/readings/{frozen,macos}/*`, `production-exam-5/readings/frozen/*` (211 reports). Replays are left out, and a reading in two reports is counted once (none was). A batch's own copy of a merged report is not read.

| Report | Page | Build | Tab stops | Distinct | Focus told | From the page | Lost focus | All utterances | Test |
|---|---|---|---|---|---|---|---|---|---|
| `macos-10` | (a live site) | 159.0.8154.6 | 62 | 53 | 21 | 0 | 0 | 28 | passed |
| `macos-5` | (a live site) | 160.0.8195.19 | 150 | 49 | 0 | 0 | 0 | 0 | passed |
| `macos-5` | (a live site) | 160.0.8195.19 | 135 | 107 | 35 | 0 | 1 | 42 | passed |
| `pass-29` | 18539 | 160.0.8195.19 | 160 | 52 | 1 | 0 | 0 | 3 | passed |
| `pass-29` | 18506 | 160.0.8195.19 | 160 | 108 | 0 | 0 | 0 | 0 | failed |
| `pass-29` | 18537 | 160.0.8195.19 | 160 | 80 | 0 | 0 | 0 | 0 | passed |
| `pass-5` | 18150 | 160.0.8195.19 | 59 | 53 | 3 | 0 | 0 | 4 | passed |
| `pass-a764-1b` | 18148 | 159.0.8154.6 | 160 | 153 | 1 | 0 | 0 | 2 | passed |
| `pass-a764-1b` | 18406 | 160.0.8195.19 | 160 | 108 | 0 | 0 | 0 | 0 | failed |
| `pass-a765-3b` | 18400 | 160.0.8195.19 | 160 | 67 | 0 | 0 | 0 | 0 | passed |
| `pass-a765-5b` | 18537 | 160.0.8195.19 | 160 | 80 | 0 | 0 | 0 | 0 | passed |
| `pass-a770-3b` | 18140 | 159.0.8154.6 | 160 | 13 | 0 | 0 | 0 | 0 | failed |
| `pass-a770-3b` | 18537 | 160.0.8195.19 | 160 | 80 | 5 | 0 | 0 | 6 | passed |
| `pass-a770-4a` | 18506 | 160.0.8195.19 | 160 | 108 | 0 | 0 | 0 | 0 | failed |
| `pass-a770-4b` | 18123 | 160.0.8195.19 | 160 | 152 | 1 | 0 | 0 | 2 | passed |
| `pass-a770-5a` | 18538 | 159.0.8154.6 | 160 | 53 | 0 | 0 | 9 | 3 | passed |
| `pass-a770-7b` | 18140 | 160.0.8195.19 | 160 | 13 | 0 | 0 | 0 | 0 | passed |
| `pass-a770-7b` | 18539 | 160.0.8195.19 | 160 | 52 | 1 | 0 | 0 | 3 | passed |
| `pass-a781r1` | 18123 | 160.0.8195.19 | 160 | 152 | 1 | 0 | 0 | 2 | passed |
| `pass-a781s3r1` | 18506 | 160.0.8195.19 | 160 | 108 | 0 | 0 | 0 | 0 | failed |
| `pass-a791s3` | 18111 | 160.0.8195.19 | 160 | 50 | 0 | 0 | 0 | 0 | passed |
| `production-exam-5` | 18626 | 160.0.8195.19 | 160 | 70 | 1 | 0 | 0 | 2 | passed |

"From the page" is how many of the focus utterances carry `focusGeometry`: a move the page's own script told. It is 0 in every row, so what focus speech these readings have is the tree's own focus (`predict.py` `sampled_focus`), which the predictor reads when the page says nothing; and the readings of the three recordings below heard no key at all.

## Against the plan's scan

The plan started from a scan of the saved reports, and this confirms it page for page. Development set, passed tests: 18539 (pass-29, a770-7b), 18537 (pass-29, a765-5b, a770-3b), 18400 (a765-3b), 18123 (a770-4b, a781r1), 18140 (a770-7b), 18111 (a791s3), all in build 160; 18148 (a764-1b) and 18538 (a770-5a, 9 focus moves lost), in 159. Failed tests: 18506 (pass-29, a770-4a, a781s3r1) and 18406 (a764-1b) in 160, and 18140 (a770-3b) in 159. Older cases: 18150 (pass-5), 3 readings of live sites in macos-5 and macos-10, and 18331 in exam 1. Exam 3's one macOS reading that the plan names (41 of 92 moves predicted and 55 reported lost) is not listed: it is told, either as speech or as lost, and was already loud.

What the script corrects, or adds:

- The plan's older cases are 18150 in pass-5 (build 160, 53 distinct stops, 3 focus utterances) and three macOS readings of live sites (macos-10 in 159 with 53 distinct stops and 21 focus utterances, macos-5 in 160 with 49 and 0, and with 107 and 35).
- 18537 in `a770-3b` has 5 focus utterances of 80 distinct stops: far from whole, and not empty like the same page in `pass-29` and `a765-5b`.
- 18140 has no speech at all, not even its load, in `a770-7b` (160, passed) and `a770-3b` (159, failed). The same page in `a764-1b` has 14 focus utterances for 13 distinct stops, a whole reading, and is not listed.

## Is "no speech at all" the same fault?

11 of the 22 have no utterance at all: 18506 (3 passes), 18537 (2), 18140 (2), 18406, 18400, 18111, and one macOS reading in macos-5. They have no load speech either, so they are not 18626's shape, where the load and one focus were told, and the plan's recordings of 18506 (`a781s3r1`, `pages-007`) show no event and no tree. They may be the same fault earlier (the page's first tree never read), or another one: this survey cannot tell, because a saved report has no count of what the runtime heard. The new `nearlySilent` report and its `heard` counts are what will tell them apart; step 2 reads the cause.

## The three recordings

`AE_RECORD` recordings hold each event the runtime was told, so the count that `predict.py` `hear` now makes for the drain (`heard`) can be made over them. The keys and focus moves of each page, as they enter `on_page_event`, and the rule of `src/silence.ts` with 162 presses (the walk's 160 Tab, 2 Escape; the 6 typed keys are not presses):

| Recording | Pages | Keys heard, by page | Named by the rule |
|---|---|---|---|
| `pass-a764-1b/159.0.8154.6/batches/pages-003` | 12 | 168 on each, but 18148: 0 | 18148 (unheard) |
| `pass-a770-4b/160.0.8195.19/batches/pages-001` | 12 | 168 on each, but 18116: 124 and 18123: 0 | 18123 (unheard); 18116 left for another site and 124 of 162 is over half, so it is not named |
| `pass-a770-7b/160.0.8195.19/batches/pages-007` | 7 | 168 on each, but 18539: 0 | 18539 (unheard) |

No other page of the three recordings is named. In 18148, 18123 and 18539 the runtime heard 0 focus moves as well as 0 keys, so a rule on focus moves alone would not have named them: the press count is what does.
