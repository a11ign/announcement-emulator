# Exam 7, scored after the fix (A11-914), from the same readings

The title is compared without the words the browser's window adds after it. Nothing else changed: no new reading of the fleet or of Foresay, and exam 7's published files keep what they were scored with.

| build | as published | scored after the fix (A11-914), from the same readings |
|---|---|---|
| 160.0.8195.19 | 96.6% (7703 of 7973), 95.4% to 97.6% | **97.1%** (7743 of 7973), 95.9% to 98.1% |
| 159.0.8154.6 | 96.7% (7707 of 7973), 95.5% to 97.6% | **97.2%** (7747 of 7973), 96.0% to 98.2% |

The intervals are 95%, from 10,000 resamples of pages, seed 20261223. In each build all 40 titles are matched, and no other unit's verdict differs. The verdict against the bars is the same: passed.

## Where the suffix came from: the worker

Read from the last `documentReady` mark of the committed raw records (`fleet-records.tar.gz`):

| records | worker protocol | NVDA | Edge | the browser was launched on | inner window | titles with the suffix |
|---|---|---|---|---|---|---|
| exam 6 | 38 | 2026.1.1 | 156.0.4314.42 | the page | 1904x1041 | 0 of 80 |
| exam 4, NVDA recapture | 41 | 2026.3.2 | 156.0.4314.42 | the page | 1904x1041 | 0 of 54 |
| exam 5, NVDA recapture | 41 | 2026.3.2 | 156.0.4314.42 | the page | 1904x1041 | 0 of 76 |
| exam 7 | 50 | 2026.3.2 | 156.0.4314.42 | `about:blank` | 1896x988 | 80 of 80 |

It is not NVDA 2026.3.2 or the Edge version. screenreader-worker's `0553fa4` (A11-879, a11ign/screenreader-worker#204) launches a cold capture on `about:blank` and then navigates, and such a window is titled with the profile and the browser's name (the worker's `docs/restore-window-a11-910.md`).

## The files

`held-out/`, `bars.txt`, `causes.txt` and `pages.md` are `production_exam.sh score`'s of the kept readings, made in a scratch copy of the exam's folder. `page-counts.json` is `page_counts.py`'s of each build's `agreement.json`. The records and the passive runs are the parent folder's: this score's `passive-runs.json` is the same bytes.

`production_exam.sh score` writes every side it finds, the Linux frozen one too. Scoring into the parent folder with this scorer would replace its published Linux figure: exam 7's scorer is `3542d93`.
