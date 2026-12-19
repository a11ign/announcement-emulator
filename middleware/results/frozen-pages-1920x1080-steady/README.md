**Every figure here is a DEVELOPMENT figure on SEEN pages, never the production figure.**

# The development set captured again on the steadier fleet (A11-669)

The 65 frozen pages of A11-630 (the same saved bytes) were captured again on the fleet at the manifest pin (control#184: core `c08b67e5`, worker 0.22.13, capture protocol 32; ten boxes, 6-10 and 12-16, 1920x1080, DPR 1), with A11-644's settings (`--passes 2 --steps 600 --probe typing,dialog`, no `frozen-page.body.json`). Foresay was read once per build with `dev_loop.sh` (pass `a11-669`, current `main`) and **that one reading is scored twice**, against A11-644's records and against these, so the change is the fleet's records alone.

## The answer

**Against the steadier fleet's records Foresay agrees on 85.9% of units in both builds, down from 97.0% (Chromium 160) and 96.4% (159) against A11-644's records.** The fleet agrees with itself on 99.8% (A11-644: 97.5%) and its `fleet-differs` units fell from 223 to 29, so the fleet got steadier and the figure got worse. The whole drop is one class, `no counterpart, links`.

| build | A11-644, committed | this reading, A11-644's records (59 pages) | this reading, new records (60 pages) | fleet agrees with itself |
|---|---|---|---|---|
| 160.0.8195.19 | 96.2% (8891 of 9246) | 97.0% (7727 of 7962) | **85.9%** (6593 of 7671) | 99.8% (13292 of 13319); A11-644 97.5% |
| 159.0.8154.6 | 95.6% (8839 of 9246) | 96.4% (7677 of 7962) | **85.9%** (6587 of 7671) | same job |

`fleet-differs` units: **238 of 9484 (A11-644) -> 223 (same reading, A11-644's records, 18143 left out) -> 29 (new records)**.

## The classes left (Chromium 160; over 1.5% of units)

| class | before (A11-644's records) | after (new records) |
|---|---|---|
| `no counterpart, links` | 0 (not in the top ten) | **554 (7.2%)**, on 18182 (75), 18158 (68), 18142 (59), 18106 (47), 18145 (42) and 18 more |
| `unexplained, stops` | 64 (0.8%) | 57 (0.7%) |
| `no counterpart, graphics` / `headings` / `formFields` | 14 / 25 / under 18 | 111 / 111 / 105 (1.4% each, just under the line) |

`no counterpart, links` reads fleet rows Foresay has none for (`'Footer menu, navigation landmark, ... ' -> ''`). On 18182 the new records' links start at the footer ('USA dot gov, link') and end at 'Skip Header, same page, link', where A11-644's start at the header; the counts are close (90 against 92, 78 of the 92 old rows are in the new list), and both new passes list the same rows. That fits A11-693 (the leaf sweeps now run from the document's end), so this is most likely the **order and wording of the fleet's new `links` sweep against Foresay's forward list**, not Foresay losing links. It was not traced to a cause here: this ticket reports, and the fix is a separate ticket.

The old A11-644 classes moved: `unexplained, stops` 153 -> 57 and `no counterpart, stops` 25 -> 14 in units (Chromium 160, 61 pages against 60).

## The records check

127 of 130 captures are real records: all `windowSize` 1920x1080, `devicePixelRatio` 1, worker `2d23761c8586acb1`, capture protocol 32. `grep -l 'cmd dot exe'` over them prints nothing. `a11ign-gate-report` (screenreader-fleet 0.16.0, the newest published) ends `CORRECTNESS: ok`. Jobs: `fj-20261219T140052Z-2de9c3` (65 pages x 2, boxes 6-10 and 12-16, 14:00-15:24Z) and one retry job `fj-20261219T155918Z-15e086` (18107; only its pass 2 is kept, because its pass 1 ran on a11y-worker-11, which was off the manifest, see below).

Left out, and why:
- **18143 (Euronews): capture-invalid (JS dialog).** The page opens a `confirm()` ("Please allow ads on this site") because the frozen server blocks its ad scripts; both passes are 300 steps of `OK, button, 1 of 2`. It is removed from `frozen-pages.json` here (64 pages), so the dev loop does not score it. The "before" column above leaves it out too.
- **18115: excluded, no fleet reading.** Both passes hit the renderer's 2 GB memory cap on two boxes (deterministic), so it was not retried.
- **18149 pass 1:** the browser showed regex101.com, not the page (URL mismatch): never retried.
- **18107 pass 2** timed out once (620 s) and was retried once on the fleet: kept.

## Limits

- One reading per build, no mean of two. The "before" and "after" columns are the same reading, so the difference is the records; the committed A11-644 column is a different Foresay commit and is history only.
- Consent banners are now answered `204` on the frozen server (A11-727), so the A11-644 column is not like-for-like on consent pages.
- 59 and 60 pages are compared in the two columns: one page has a pair of records on one side only.
- The self-agreement figure is the job as fetched, before the 18107 retry was added.
- The 8-way shard asked for does not exist in `dev_loop.sh`: Playwright's own workers are its shards, 4 here (sized from the host's free memory); the reading took 22 minutes for both builds.

[`figures.json`](figures.json), [`bars.txt`](bars.txt) and [`causes.txt`](causes.txt) are `round2_records.py`'s output from the after-scoring. The records are in `fleet-records.tar.gz` (`fleet-records.sha256`, `fleet-job.json`).
