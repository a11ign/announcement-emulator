# Idle boxes in a same-box comparison of the two readers (A11-1132)

Run 2026-12-29 to 2026-12-30. It answers A11-1119's check 1 (in the next comparison of two readers, under 1 box idle on average while jobs wait) and compares our reader with guidepup on every development page.

## The idle figure: pass, mean 0.11

`a11y_fleet_idle_boxes_while_jobs_wait`, read once a minute with `control`'s `src/fleet-figures/push.ts --print`.

| What | Value |
|---|---|
| First submit | 2026-12-29T23:51:09Z |
| Last end of the 36 comparison jobs | 2026-12-30T05:22:58Z |
| Samples between them | 332, of which 19 could not be read (empty rows) |
| Mean over the 313 read | **0.11** (passes: under 1) |
| Samples with a job waiting, and their mean | 313, 0.11 (every sample read had a job waiting) |
| Highest sample | 5 |

The 19 unread samples cannot turn the pass: with all 11 boxes idle in each of them the mean over 332 would be 0.73.

The samples, with the jobs waiting and the idle boxes' names, are in [`samples.csv`](../middleware/results/two-readers-same-box-idle/samples.csv).

**Where the idle boxes are.** Of the figure's sum of 34, 9 is nine samples with one box idle each, between 00:40Z and 05:10Z. The other 25 is from 05:11Z to 05:22Z, the last 12 minutes, when this run's last jobs were starting and ending: up to five finished boxes stood idle while one or two jobs waited. The samples hold the number of waiting jobs, not which ones. The only other ticket's job submitted in the window was `A11-1142`'s (6 captures, 02:31:19Z).

**After the comparison.** The sampler stayed on until 06:56Z, through the retake and second tries below. Over all 394 samples read from the first submit to 06:56Z the mean is **1.40**. That period is not part of the figure: it holds one-capture-at-a-time tries on two boxes, while the other nine had been given back or were being given back.

## The run

| What | Value |
|---|---|
| Pages | all 127 compared pages and the 2 reported apart, three passes (one for the 2 apart), both readers: 766 captures |
| Order | the pages that differed in A11-1050 or were read again by A11-1126 are batches 1 to 3 |
| Jobs | 36 (18 batches), all submitted by 23:59:32Z; batch 1's first job ended at 00:12:54Z |
| Boxes | a11y-worker-6 to 16; no job was queued or running and no box leased at the first submit |
| Same box | in the 36 jobs, all 383 pairs of page and pass ran on one box for both readers (not so for the second tries, below) |
| Worker | 0.39.12, worker code `3cc7b290720478ee`, core `ead6acdcc4c1` |
| Add-on | run 52580393905, put on with `fleet:own-nvda` |
| NVDA, Edge | 2026.3.2, 156.0.4314.42 |

**Before the first job:** `fleet` with no command printed `--same-box-as <job>   to compare two jobs: each page and pass on the box that read it there`; `fleet status` showed all three copies of control at `635c35edc`, which holds `cbae118b8` (the merge of control#267); the checkout of announcement-emulator held #438, and the lines of `two_readers design --jobs` ended `--same-box-as "$first"`. `check-pages`: 129 of 129 pages answered.

**`not on the same box:` lines: none** (`fleet job status` of all 36 jobs; no manifest has a `moved` entry).

| Batch | Pages x passes | First job (done/failed) | Second job (done/failed) |
|---|---|---|---|
| 1 | 9 x 3 | `fj-20261229T235115Z-252e4f` guidepup 27/0 | `fj-20261229T235120Z-210c5e` own 27/0 |
| 2 | 9 x 3 | `fj-20261229T235132Z-2c855f` own 27/0 | `fj-20261229T235144Z-310fc6` guidepup 27/0 |
| 3 | 4 x 3 | `fj-20261229T235200Z-249eed` guidepup 12/0 | `fj-20261229T235216Z-08cd51` own 12/0 |
| 4 | 9 x 3 | `fj-20261229T235228Z-14eff7` own 27/0 | `fj-20261229T235240Z-20b823` guidepup 27/0 |
| 5 | 9 x 3 | `fj-20261229T235255Z-20f90e` guidepup 27/0 | `fj-20261229T235314Z-0cbe23` own 27/0 |
| 6 | 9 x 3 | `fj-20261229T235326Z-207173` own 27/0 | `fj-20261229T235338Z-322381` guidepup 27/0 |
| 7 | 9 x 3 | `fj-20261229T235350Z-3dafda` guidepup 27/0 | `fj-20261229T235410Z-26849e` own 27/0 |
| 8 | 9 x 3 | `fj-20261229T235423Z-087bb3` own 27/0 | `fj-20261229T235435Z-1f82a9` guidepup 27/0 |
| 9 | 9 x 3 | `fj-20261229T235450Z-1ffe3d` guidepup 27/0 | `fj-20261229T235508Z-2189bc` own 27/0 |
| 10 | 9 x 3 | `fj-20261229T235521Z-17070a` own 27/0 | `fj-20261229T235533Z-109916` guidepup 27/0 |
| 11 | 9 x 3 | `fj-20261229T235545Z-0b82af` guidepup 26/1 | `fj-20261229T235600Z-2e96ed` own 26/1 |
| 12 | 9 x 3 | `fj-20261229T235616Z-264581` own 27/0 | `fj-20261229T235628Z-39c324` guidepup 27/0 |
| 13 | 9 x 3 | `fj-20261229T235641Z-07d30c` guidepup 27/0 | `fj-20261229T235656Z-1ecd2d` own 27/0 |
| 14 | 9 x 3 | `fj-20261229T235715Z-04730f` own 27/0 | `fj-20261229T235727Z-10709d` guidepup 27/0 |
| 15 | 5 x 3 | `fj-20261229T235739Z-150c02` guidepup 15/0 | `fj-20261229T235753Z-33cfd0` own 15/0 |
| 16 | 1 x 3 | `fj-20261229T235813Z-0c75a2` own 3/0 | `fj-20261229T235825Z-1d36ef` guidepup 3/0 |
| 17 | 1 x 1 | `fj-20261229T235837Z-25892f` guidepup 1/0 | `fj-20261229T235850Z-1240bd` own 1/0 |
| 18 | 1 x 1 | `fj-20261229T235908Z-16e241` own 1/0 | `fj-20261229T235921Z-2af43b` guidepup 1/0 |

The two failed captures are page 18527, one a reader: the page's renderer crashed while it loaded.

**Boxes afterwards:** all 11 are back on the production version: `fleet:status` reads worker code `e0750baae1d7c498` on a11y-worker-6 to 16 and lists no trial. They went back in three groups as each was no longer needed.

## A capture whose browser ended part way

All 766 captures and the later tries were searched for the signs in the ticket's Decision. A count of 0 Edge processes is also recorded before the browser is launched, so it was read only after the browser had been counted.

| Capture | Reader | Lost |
|---|---|---|
| page 18506, pass 1, `fj-20261229T235533Z-109916`, a11y-worker-11 | guidepup | `field`, `focusContext`, `focusReveal`, `routeChange`, `escape` |

guidepup lost 1 capture, ours none. It was taken again on its box (`fj-20261230T051752Z-0faaf7`); that one read Edge's toolbar notice and does not count, and was not taken a third time. So `compare` lists 18506 as not compared (two guidepup captures). Compared with the broken capture kept and the five lost channels left out, **432 of 432 units are alike**. None of them counts as a difference caused by a reader's words.

## Refused captures and second tries

28 captures did not count, 27 of guidepup's and 1 of ours:

* 23 of guidepup's read Edge's toolbar notice;
* 3 of guidepup's had another title than the page's record (18164 twice, 18180 once);
* 1 of each reader was the failed renderer load of 18527.

Each had one second try, by A11-1050's rule, but on a11y-worker-11 and 16, the two boxes still on the trial: `fj-20261230T052435Z-37bcb4`, `fj-20261230T052458Z-05fd95`, `fj-20261230T052517Z-3e41b9`. All 28 count. Four of them ran on their first capture's box; for the pages and passes of the others, the two readers' captures that are compared are **not from one box**.

## What separates the readers

`python3 -m two_readers compare`, with the four later jobs as `--retries`. The report, which names units by number and holds no page text, is [`report.json`](../middleware/results/two-readers-same-box-idle/report.json).

| Pages (of 127) | Count |
|---|---|
| alike | 51 |
| varies (only the page's own movement) | 34 |
| cut by the clock | 24 |
| apart | 17 |
| not compared (18506, above) | 1 |

* **Units:** 49,728 alike, 555 the page, 342 not asked of both, 72 candidates.
* **Cut by the clock:** all 342 units, on 29 pages, were lost on guidepup's side and none on ours.
* **How often:** no channel's varying units differ between the readers more than swapped labels would (lowest chance 0.37).
* **Seconds a page:** guidepup 345, ours 188.

**Read the 72 as candidates.** A11-1050's rule calls a unit `caused by a reader` only after three more captures a reader separate it 6 against 6. Those rereads were not taken, so each is 3 against 3. They are sorted below from this run's captures, the kept captures of earlier runs and `explain`.

### The sorting

Each unit's answer is in [`units.csv`](../middleware/results/two-readers-same-box-idle/units.csv).

| Answer | Units | Pages | On what |
|---|---|---|---|
| **Our reader is wrong** | **0** | | |
| **Not explained** | **28** | 18132, 18153, 18166, 18170, 18657, 18685 | below; A11-1050 counts these beside "ours is wrong" |
| The page's time | 23 | 18176 (19), 18170 `stops` (2), 18708 (2) | A11-1126's captures of ours held to guidepup's moments (release 0.39.10, not this run's) have guidepup's words |
| guidepup's: a count read part way | 6 | 18111 `transcript` 63, 18632 (4), 18708 `transcript` 158 | the page's script and data (A11-1050); guidepup's figure is a part-way one, differing between captures or runs, ours is the final one |
| guidepup's: its bare Control | 5 | 18606 (2), 18654 (3) | A11-1135; its two `focusContext` units are an inference there |
| guidepup's: words the page says by itself | 3 | 18107 (2), 18164 (1) | the ticket's Decision for 18107; 18164's Escape is the same kind (A11-1122) |
| Accepted (A11-1135) | 3 | 18634 `links` 54, 18511 `transcript` 32 and 458 | A11-1135. For 18511 it named the clock and the slider's stop; these are the same slider's line, an inference |
| Only ours records late speech | 4 | 18111 and 18155 `routeChange` | ours has "Loading page" after Enter, guidepup `""`. Worker 0.39.12 counts speech that comes late for its key (A11-1133). guidepup's captures hold no time for keys, so that the words came late is an inference |

**"No difference caused by our reader" cannot be said:** 28 units are not explained, the candidates were not reread, and 18506 was compared only in part.

Since A11-1050: 18633 (`off screen`, A11-1124) and 18109 (the placeholder, A11-1130) no longer separate the readers.

## Not explained

The `explain` output is on the agents host under `~/.local/share/a11ign/fleet-records/a11-1132/out/explain/<page>/`; it holds page text. "Paced" is a capture of our reader held to guidepup's moments (`ownPace`, A11-1126).

### 18132 `routeChange` 5, 8

* **`explain` output:** `18132/all.txt`
* **Ruled out, and by what:** the key without its physical key (this add-on build has A11-1130, and the units still differ); chance within one reader (each reader agrees with itself in three captures).
* **The next thing to check:** one paced capture. If it has guidepup's answer (the document), it is the page's time; if ours (the button), compare the focus events after the Tab, where guidepup's bare Control is the first suspect.

### 18153 `transcript` 11 to 16 and 89 to 94

* **`explain` output:** `18153/all.txt`
* **What it shows:** a slide carousel. guidepup's reading starts when the page is about 7 s old, ours when it is about 17 s old. Age fits more kept captures than the reader alone does, by two or three: for units 11 to 13 the age at the start of reading, 28 of 28 against 25; for 89 to 94 the age at the unit's key, 12 or 13 of 12 or 13 against 10 or 11.
* **Ruled out, and by what:** the reader alone, only in part, by those three captures.
* **The next thing to check:** one paced capture. guidepup's slide means the page's time; ours means the reader.

### 18166 `stops` 148 to 150, `escape` 1 to 4

* **`explain` output:** `18166/all.txt`
* **What it shows:** guidepup's Tab walk and Escape meet an email field and its button, ours a close button. The walk ends at about 130 s under guidepup and 84 s under ours. For `stops`, age fits 32 or 33 of 33 (the reader alone: 31 or 32); for `escape`, 26 of 31 (25).
* **Ruled out, and by what:** nothing for certain.
* **The next thing to check:** one paced capture, as above.

### 18170 `transcript` 19, 40, 64 to 66

* **`explain` output:** `18170/all.txt`
* **What it shows:** a carousel's cards in another order.
* **Ruled out, and by what:** the page's age alone: A11-1126's paced captures keep our words.
* **The next thing to check:** a capture of each reader with A11-1138's page timeline, to see which focus, scroll or timer moves the carousel.

### 18657 `transcript` 189

* **`explain` output:** `18657/transcript-189.txt`
* **What it shows:** ours says "clickable" where guidepup says a level 2 heading, in all three captures.
* **Ruled out, and by what:** nothing: age and reader fit the kept captures equally (25 of 31).
* **The next thing to check:** one paced capture.

### 18685 `formFields` 5

* **`explain` output:** `18685/formFields-5.txt`
* **What it shows:** ours lists an email field; guidepup's three captures of this run do not, though 11 of its earlier kept captures did. Age at the end of the sweep fits 30 of 31 (the reader alone: 27).
* **Ruled out, and by what:** a field guidepup never lists, by those 11 captures.
* **The next thing to check:** one paced capture.

## Where the run departed from the ticket's wording

* **18 batches, not 5,** by the ticket's Decision of 2026-12-29 (all development pages). The batches are not `design`'s own: the differing pages were put first, and the job files written with `design.job_files`, with this ticket's key as the label.
* **The run took 5 h 32 min,** over the 5 hours of that Decision; every page was read.
* **The second tries ran on a11y-worker-11 and 16**, not each on its own box (above).
* **The later jobs** (one retake, three of second tries) are outside the idle figure.
