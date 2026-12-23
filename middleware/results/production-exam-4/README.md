PASS on Linux (frozen); macOS (live) not met

# The fourth production exam: Foresay on fresh held-out pages after the leaf-sweep fix (A11-739)

Bar (a): **at least 90% word agreement on 20 or more fresh pages, no failure class over 2%.** Foresay was read at #148's merge commit `4ce42a4d4afbcabc05b4b96cf5c106a5e6570139` (#148 had merged when the capture ended; the pull requests after it on `main` are not read). The rule is [`rule.md`](rule.md), committed with 400 candidates before any was opened. **Nothing was tuned on these pages.** This exam took 27 pages, not the 30 asked for: the rule's floor of 26 was met, so no candidate was added (see the first table). It was also run under an instruction to stop the selection checks at 36 passing pages; 36 were not reached, and the selection's own checks had already finished.

## Figures (Foresay vs the fleet, without `fleet-differs`, as the bar reads it)

| build | Linux frozen (judged) | pages | macOS live (reported beside) | pages | fleet against itself |
|---|---|---|---|---|---|
| 160.0.8195.19 | **92.8%** (2140 of 2307) | 22 | 79.8% (1648 of 2066) | 20 | 89.8% (4821 of 5370, 25 pages) |
| 159.0.8154.6 | **92.8%** (2141 of 2307) | 22 | 82.6% (1707 of 2066) | 20 | same job |

With the `fleet-differs` units counted too (82 on Linux, 66 on macOS): Linux 91.3% / 91.3%, macOS 79.1% / 81.9%. With the units of sweeps the fleet did not finish counted too (356 on Linux), the Linux figure is 89.8% on both builds: the bar reads without them (A11-665), and this is reported so that nobody reads 92.8% as the whole story.

* **Linux frozen: PASS.** Figure met on both builds, 22 pages compared (of 20 needed), no class over 2% counting only Foresay's own, spread between the two fleet runs 0.1 and 0.3 points.
* **macOS live: not met.** 79.8% / 82.6% is under 90%, `unexplained, stops` is over 2% (5.7% / 5.6%, 91 of its 118 units on allbirds.com alone), and on 159 the two fleet runs differ by 4.3 points. [`unexplained-stops.md`](unexplained-stops.md) says that class was **not** judged unit by unit.
* The fleet agreed with itself on 89.8% of units on these pages (A11-665: 96.7%; A11-669's steadier capture of exam 3: 98.7%), so the ceiling here is lower than before.

## Every class over 1% of a reading's units

Counted against the bar: Foresay's own; the others are the fleet's page state (an open panel, banner, redirect) and are listed because the ticket asks for every class over 1%.

**Linux frozen, 160 (2307 units)**
  * `page state, stops` 64 units = 2.8% (fleet page state)
  * `page state, formFields` 43 units = 1.9% (fleet page state)
  * `no counterpart, headings` 37 units = 1.6% (Foresay's own)
  * `unexplained, links` 27 units = 1.2% (Foresay's own)
  * `page state, links` 27 units = 1.2% (fleet page state)
  * `unexplained, stops` 24 units = 1.0% (Foresay's own)

**Linux frozen, 159 (2307 units)**
  * `page state, stops` 58 units = 2.5% (fleet page state)
  * `page state, formFields` 43 units = 1.9% (fleet page state)
  * `no counterpart, headings` 38 units = 1.6% (Foresay's own)
  * `unexplained, links` 27 units = 1.2% (Foresay's own)
  * `page state, links` 27 units = 1.2% (fleet page state)

**macOS live, 160 (2066 units)**
  * `page state, stops` 224 units = 10.8% (fleet page state)
  * `page state, links` 173 units = 8.4% (fleet page state)
  * `unexplained, stops` 118 units = 5.7% (Foresay's own)
  * `page state, formFields` 71 units = 3.4% (fleet page state)
  * `page state, graphics` 45 units = 2.2% (fleet page state)
  * `no counterpart, stops` 40 units = 1.9% (Foresay's own)
  * `no counterpart, formFields` 38 units = 1.8% (Foresay's own)
  * `chromium build, stops` 37 units = 1.8% (Foresay's own)
  * `unexplained, links` 35 units = 1.7% (Foresay's own)
  * `page state, headings` 33 units = 1.6% (fleet page state)
  * `unexplained, graphics` 22 units = 1.1% (Foresay's own)
  * `no counterpart, graphics` 21 units = 1.0% (Foresay's own)
  * `page state, lists` 21 units = 1.0% (fleet page state)

**macOS live, 159 (2066 units)**
  * `page state, stops` 230 units = 11.1% (fleet page state)
  * `page state, links` 191 units = 9.2% (fleet page state)
  * `unexplained, stops` 116 units = 5.6% (Foresay's own)
  * `page state, formFields` 64 units = 3.1% (fleet page state)
  * `page state, graphics` 48 units = 2.3% (fleet page state)
  * `no counterpart, stops` 40 units = 1.9% (Foresay's own)
  * `unexplained, links` 35 units = 1.7% (Foresay's own)
  * `page state, headings` 33 units = 1.6% (fleet page state)
  * `page state, lists` 26 units = 1.3% (fleet page state)
  * `unexplained, graphics` 22 units = 1.1% (Foresay's own)
  * `no counterpart, graphics` 21 units = 1.0% (Foresay's own)

On Linux the largest of Foresay's own is `no counterpart, headings` (37 / 38 units = 1.6%, 29 of them on one page, 18419). The page state classes on Linux (`page state, stops` 2.8% / 2.5%) are over 2% too; the bar does not count them, and they were not judged unit by unit either.

## Pages used and pages excluded

| step | pages | why they leave |
|---|---|---|
| candidates | 400 (80 in each of gov, education, commerce, news, app-like) | |
| resolved to the same final address from two boxes (a11y-worker-7, -8) | 239 | 156 not resolved from two boxes (either box got no answer or 400 and up), 5 differ between the boxes |
| the selection (`--quota 8 --most 48`), DOM test, A11-626 | 45 | 100 had fewer than ten tab stops or no text field, 65 passed the test and were not taken (quota), 26 redirect to another host or page, 3 not opened |
| seen-host check against the shared frozen-pages server's list | 44 | 1 (play.rust-lang.org) |
| login check | 44 | none (no password field on any; no login path) |
| gate (saved copy vs live load, within 20%, no dialog) | **27** | 17 dropped: 11 counts more than 20% from the live load, 4 a load timed out, 1 no snapshot, 1 a different title. **None for a JavaScript dialog**: no selected page opened an alert, confirm or prompt on load or from its copy. |
| after the capture | **26** | 1: 18405 (ehawaii.gov) a capture ended on another address (URL mismatch, not retried). None `browser error page`, none `differ between boxes`. |
| compared on Linux frozen | **22** | 4 not compared by the measure on either build: providenceri.gov, juneauempire.com, memphis.edu, delaware.gov (the measure gives no reason in this folder; the per-page table shows `not compared` on all four readings) |
| compared on macOS live | 20 | 6 not compared: those 4, tuftandneedle.com and unm.edu |

[`rule.md`](rule.md)'s freeze note says "15 of 42" for the gate: the gate loaded 44 pages and dropped 17 (the 2 pages with no snapshot or a timed-out copy are in the 17). The categories of the 27 frozen pages: gov 8, education 8, commerce 7, news 2, app-like 2. News and app-like pages mostly fail the DOM test, the redirect test or the gate, so **the verdict says little of news and app-like pages**.

Per-page figures are in [`pages.md`](pages.md). The frozen pages were never committed; no third-party page bytes and no speech are in this folder.

## Capture, boxes and gate

[`boxes.md`](boxes.md): one job on 11 ready boxes, the lease list quoted, a11y-worker-11's 5 captures dropped (old provision, 1024x768), two failed captures (neither a timeout, so nothing was retried), `CORRECTNESS: ok`. The first job (`fj-20261219T192233Z-254cb1`) was submitted with the wrong pages file and captured nothing.

## Timeline

* 18:34Z ticket read; rule and candidates committed before any candidate was opened.
* 18:47Z to 19:14Z resolved from two boxes, selected, recorded; 19:17Z gate; 19:22Z freeze commit named (`freeze.json`, `7ee9863`); 19:23Z capture job `fj-20261219T192326Z-1e08ae`.
* Linux frozen readings 20:06Z to 20:11Z (8 shards each). macOS: stamp pushed 20:07Z, run `50533800631` (2 builds x 4 shards) ended 20:14Z; its artifacts were downloaded and deleted.
* Foresay commit: [`freeze-readings.json`](freeze-readings.json).

## Honest limits

* 27 pages, not 30; the class mix is skewed to gov, education and commerce.
* macOS (live) reads live pages, not the copies the fleet captured; `allbirds.com` alone makes most of its worst class.
* The macOS `unexplained, stops` class over 2% was not judged unit by unit (budget).
* The two fleet runs on 159 / macOS differ by 4.3 points, so that figure moves. A11-741 shows that is the set of pages each fleet run compared, not the macOS reading: on the 18 pages both runs compared it is 85.4% against 85.3%. The macOS gap's split into page drift, platform and the rest is in [`macos-gap/`](macos-gap/README.md).

## The page clock (A11-765)

The exam-4 home's snapshots had no `clock`, so Foresay read each page on the real clock of the reading's day, while the fleet read the same bytes on 2026-12-19: a page that shows a date relative to today ("7d") was a day or more apart. On 2026-12-20 the home was set in place, after every `index.json` was copied to `~/.local/share/a11ign/production-exam-4/index-before-a11-765/<page>/index.json`:

```sh
python3 middleware/agreement/frozen_pages.py set-clock-from-records ~/.local/share/a11ign/production-exam-4/snapshots ~/.local/share/a11ign/production-exam-4/serve.json ~/.local/share/a11ign/production-exam-4/records
```

27 snapshots got the earliest `capturedAt` of their page's records (2026-12-19T19:26:53.772Z to 2026-12-19T19:55:48.081Z); 15 of the 42 snapshots have no record and have no clock, as before. `frozen_pages.py serve` on the home prints `ready 42 pages, 27 with a clock, 0 with frozen timers`. The fleet's records and the pages' bytes are unchanged; only Foresay's reading moves. Timers are not frozen here: the records were captured with live timers.

## The home's score was made again (A11-893)

The home's table of units (`units/README.md`) could not be built: `readings/macos` had been replaced at 23:13Z on 2026-12-19 by A11-744's later macOS readings, and `measure.py` had changed since the score. On 2026-12-23 the scored macOS readings were put back (from `macos-merged-<build>/held-out/`) and the home was scored again with the measure of that day, only to build the table. Nothing was deleted: the earlier score is in the home's `score-before-a11-893/`, the replaced readings in `readings-replaced-a11-893/`.

**The figures and the verdict above do not change**: they were made with the measure of the scoring day. The home's `score/` now holds other ones, so do not quote them as the exam's. Linux frozen reads 93.0% on 159 (2180 of 2345) and 92.9% on 160 (2179 of 2345) there, against 92.8% and 92.8% above, because the measure changed.
