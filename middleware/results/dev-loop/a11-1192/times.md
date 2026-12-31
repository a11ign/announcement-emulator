# A11-1192: where the slowest pages' time goes (159, seconds)

Base: `main` at 20d086a1. Branch: this change. Both read 18112, 18519 and 18144 (and the six guard pages) with `dev_loop.sh --only 18112,18519,18144 --record` on the agents host, which other tickets' readings shared: **no reading was made on a quiet host.**

## The base, by part (first reading)

| | 18112 | 18519 | 18144 |
| --- | --- | --- | --- |
| Whole test | 1083 | 820 | 730 |
| Before the lists | 2 | 3 | 3 |
| The load's lists | 114 | 52 | 99 |
| Second reading of the lists | 887 | 712 | 436 |
| The rest (Tab walk, Escape, typing) | 176 | 91 | 251 |

Inside the second reading (from the recording: when each `asked-scrolled` and each tree arrived):

| | 18112 | 18519 | 18144 |
| --- | --- | --- | --- |
| Scroll done to tree here (the tree reads) | 382 | 418 | 164 |
| Tree here to next scroll done (walk, next scroll, wait for stillness) | 314 | 218 | 149 |
| In neither | 191 | 76 | 123 |

Over the whole test: tree reads 411, 473 and 236 (`run.json`); speech 14, 31 and 32. A tree read is the browser's answer and then Python's conversion of it. Over the reads of the second reading that `AE_PROFILE` could be matched to a page: browser 94, 125 and 41; conversion 263, 260 and 113. **The conversion was the biggest single part.**

## Conversion per tree read, before and after

| | 18112 | 18519 | 18144 |
| --- | --- | --- | --- |
| First readings, mean in the second reading of the lists: base | 1.02 | 0.63 | 0.50 |
| the same: branch | 0.72 | 0.46 | 0.28 |
| The browser's part of the same reads: base / branch | 0.36 / 0.38 | 0.30 / 0.33 | 0.18 / 0.17 |

The same saved answers of the browser converted by both trees (3 trees a page, alone, no browser), milliseconds a tree, 159: 18112 976 to 525, 18519 615 to 335, 18144 480 to 248 (measured before the last refactoring, which gave the same output).

## Whole pages, before and after

Two readings of each side. The plan's one-reading stop rule did not apply: the difference is under a quarter. In each pair the base ran first.

| | 18112 | 18519 | 18144 |
| --- | --- | --- | --- |
| Whole test, base | 1083, 1126 | 820, 842 | 730, 731 |
| Whole test, branch | 1093, 940 | 800, 688 | 666, 640 |
| Second reading of the lists, base | 887, 907 | 712, 729 | 436, 413 |
| Second reading of the lists, branch | 863, 745 | 689, 587 | 369, 352 |

On the means the whole test is 8%, 10% and 11% shorter and the second reading 10%, 12% and 15%. **The host was not quiet and not equally loaded**: a reading took 20 to 30 minutes of wall time for the same nine pages (17 for the last branch one). 18112's first branch reading was no faster than its base. The conversion per read above is the steadier measure.

| Conversion per tree read, second pair | 18112 | 18519 | 18144 |
| --- | --- | --- | --- |
| Base | 1.04 | 0.65 | 0.48 |
| Branch | 0.64 | 0.40 | 0.27 |
| The browser's part, base / branch | 0.36 / 0.34 | 0.31 / 0.29 | 0.17 / 0.16 |

## The words

* First pair of readings: the lists and all 528 other spoken records of the three pages are identical.
* Second pair: the lists are identical and the branch's spoken records are those of its first reading and of the base's first. The base's second reading differs from all three in one record on 18112 and one on 18519: a live page under `main` alone.
* `compare_replays.py origin/main` over the base's new recordings of the three pages: 3 same, 0 different, 0 failed. A replay takes the trees as recorded and does not convert them, so the next line is what covers the change.
* The browser's answers for 28 saved pages (159) and for 18112, 18519, 18144, 18114, 18173 and 18511 (160), converted by `main` and by the branch: identical output for every page.

## What is left

* In the second reading, 94%, 65% and 76% of a tree's nodes are identical to the read before, and 99.8%, 99.7% and 99.9% are identical but for where they are and `off screen`. No read gave the same tree as the one before. So nearly all of each conversion and of the walk's rebuild is done again for a page that has not changed.
* Reusing it safely needs a change in `axtree.py`, which is outside this ticket's paths. The route inside them (`incremental.py`: keep the tree where only boxes moved) is refused on these pages by the page itself: its document is changed between scrolls, or it has a shadow tree.

## The owner's files

`cdp.py` sums a run's tree reads (`fullMs`) without the split into browser and conversion, so `run.json` cannot say it; `AE_PROFILE` does, read by read. Nothing was changed in `page-clock.ts`, `cdp.py` or `main.py`, and the clock was not studied. The cost the ticket's Decision says is fixed by the owner (Playwright's search of earlier calls) is in the whole-test figures above.
