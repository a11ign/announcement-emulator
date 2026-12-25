# A11-940, step 1 of 2: each page's peak memory is in the report, and a tab that grows fails alone

The corpus walk now reads, once a second, what its browser and its whole copy hold (`sample-suite/tests/corpus/memory.ts`), attaches the peaks to each test as `test-memory.json`, and closes a tab over 1500 MB, which fails that page alone: the probe ends that renderer process and closes the page that crashes with it. It does not ask the tab first, since a tab in a loop that never ends answers nothing. `agreement/page_memory.py table <readings dir>...` prints the pages by their whole copy, and `suggest` the figure step 2 sets.

The next full pass gives the table of the 10 largest pages only if it is read from a `main` that holds this step.

## Why 18115 grew

18115 (businessinsider.com) was loaded twice by this walk with no Foresay attached (`playwright.plain.config.ts`), on 2026-12-24, from saved copies:

| saved copy | walk | largest renderer, resident | whole copy |
|---|---|---|---|
| repair left out (no limit of 8 live intervals a callback) | closed at the limit, 27 s in, during the Tab walk | 1611 MB | 1833 MB |
| as served since 2026-12-22 (`frozen_pages.py`, A11-838) | passed, 69 samples | 228 MB | 503 MB |

So the growth is the page's own script (a callback that arms another interval of itself on every tick), it happens in a browser with no Foresay, and the saved copy's repair removes it. A run with the repair left out now ends for that page alone, with `the tab of <address> held <n> MB, over the limit of 1500 MB`.

The comment in `dev_loop.sh` that says one saved page grows its tab without end is older than the repair; step 2 corrects it.

## The reading of 18115 and 18128

`dev_loop.sh <out> --only 18115,18128` with Foresay, both builds, 2026-12-24, 8 shards (pass-1, commit 1357787). No tab came near the limit. The copy's sum holds the Playwright runner, its worker, the browser and four `python3` processes (the runtime and its readers).

| page | build | largest renderer MB | browser MB | whole copy MB | renderer growth over the Tab walk MB |
|---|---|---|---|---|---|
| 18115 | 159.0.8154.6 | 195 | 328 | 925 | 62 |
| 18115 | 160.0.8195.19 | 199 | 342 | 965 | 60 |
| 18128 | 159.0.8154.6 | 190 | 292 | 891 | -19 |
| 18128 | 160.0.8195.19 | 197 | 318 | 901 | 44 |

The renderer columns are `Pss` + `SwapPss`; the limit also reads `VmRSS`. Of the 6 guard pages read beside them, the largest whole copy was 851 MB (18609). No page of these 8 held more than 965 MB.

## The pages that grow by more than half over their Tab walk

In the table of the reading (all 8 pages), three do: 18113 (largest renderer 79 to 131 MB), 18137 (52 to 105) and 18179 (41 to 101). These come from the 8 shards of that reading; each was then walked alone, one page at a time, and read as resident memory, 2026-12-25.

| page | walk with no Foresay | with Foresay | with Foresay, a second walk of 160 Tabs after the first |
|---|---|---|---|
| 18113 | 160 to 166 MB | 183 to 238 MB | 233 MB |
| 18137 | 123 to 129 MB | 146 to 206 MB | 201 MB |
| 18179 | 121 to 127 MB | 141 to 205 MB | 202 MB |

(The plain figures are from the first and last sample of the Tab walk; the Foresay ones from a reading before and after each walk, and every 5 s between.)

The four ordinary causes:

* **The page's own script, or a timer frozen by the copy:** no. With no Foresay the same walk adds 6 MB.
* **A list Foresay keeps:** not found. Its page script alone (`LISTENER`, `runtime/cdp.py`) left 18179 and 18113 as a plain browser does (+4 and +5 MB). The runtime's own lists are in its Python process, not in the tab. A list in the tab that grew with each Tab would grow on the second walk, and none did.
* **A cache:** yes, Chromium's, from what Foresay asks of the tab to read it. `Accessibility.enable` alone added 29 MB on 18179 (46 to 75), and 1 MB on 18113. It was not given back when accessibility was turned off again. Which of the runtime's other reads accounts for the rest was not isolated.

It levels off: the rise is in the first walk, and the second adds nothing. It is the price of reading a page's tree, so nothing was changed in Foresay.

## The marks

Against the pass `owner-5`, and against a reading of the same pages with `main`'s code (commit 42fa006, pass-2):

* **18115, the `off screen` of the Instagram and Snapchat links (stops #109 and #110).** Missing in the reading with the probe, present in the `main` reading. Walked alone and in turn, 6 times each with `main`'s suite and with the probe, plus 1 each before: Snapchat's `off screen` was missing in 2 of 7 walks of `main` and 1 of 7 with the probe. It comes and goes without the probe.
* **18128, graphic #6 (`Main navigation, navigation landmark`).** Missing in the 160 build in the reading with the probe (one of the two readings of the branch held both forms), present in the `main` reading. One walk at a time, 5 walks of each suite all had it. Side by side, 4 at a time, the two suites in turn, the load sweep lacked it in 11 of 24 walks of `main` and 13 of 24 with the probe: it comes and goes under load without the probe.
* **18128, three form fields** read as misses before and after; only the class they are counted under differs.

The guard page 18609 was not compared in the 159 build, in the `main` reading too.

## What is not shown

* That no other page grows: these readings hold 8 pages of 220. The next full pass holds them all.
* That 18115 was the page of 2026-12-16. It is the page the development loop's README names, and nothing here read that day's run.
* The figure for a copy. It is step 2's, from the full pass.
