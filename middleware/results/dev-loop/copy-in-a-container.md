# A copy in a container beside a copy in a scope (2026-12-31)

Measured on the compute server (16 cores, 128 GB, K3s 1.37.4) with `copy_pod.py` and the image of `copy-image/Containerfile`: 16 development pages in eight copies at once, two pages a copy, Chromium 160.0.8195.19. The direct rounds ran the same command with no cluster and no limit.

| | direct, 5 rounds | containers, 2 rounds |
|---|---|---|
| a round | 182 to 183 s | 193 s and 184 s |
| copies that ended well | 40 of 40 | 16 of 16 |
| lines of speech | 2580 or 2581 | 2580 and 2579 |
| lines that differ between two rounds of the kind, on average | 7.5 | 6.0 |

Between a direct round and one in containers 8.4 lines differ on average. Of the 21 ways to pick five of the seven rounds, 6 set the two groups at least as far apart as the real one, so these rounds do not show a difference that the containers cause. Two rounds are few: a small difference would not be seen.

A run with nothing to do takes 0.8 s in all. With a limit of 200 MiB the kernel ended the one process that grew and the rest of the run went on. With the caller killed (SIGKILL) nothing of the copy was left 1.5 s later, a process in a session of its own included.

Two faults came out only with real pages, and both are tested now:

* The host's language is not in the image. Foresay's runtime ended at once, the tests still passed, and no speech was recorded. The command is given `C.UTF-8`.
* Each container had process numbers of its own, so two copies wrote the fonts' settings under one name. The containers share the computer's numbers.

## How many at once (2026-12-31)

The same 56 pages read at each count, twice but for 8, each copy taking the next page as soon as it was free. The pages an hour are those of the time in which every copy had a page.

| copies | pages an hour | seconds a page | processors in use | memory of all | lines that differ from the reading with 8 |
|---|---|---|---|---|---|
| 8 | 378 | 76 | 24% | 11 GB | |
| 24 | 1040 | 83 | 80% | 25 GB | 22 and 23 |
| 40 | 1365 | 106 | 99% | 37 GB | 83 and 78 |
| 56 | 1479 | 136 | 100% | 50 GB | 105 and 94 |

The two readings at 24 differ from each other in 19 lines, so 24 copies say what 8 do, as far as two readings can tell. At 40 and 56 they do not. Without two pages that move by themselves (18164, 18107), 15 places differ between 8 and 24, 51 between 8 and 40 and 59 between 8 and 56; about 30 of those at 40 and at 56 are one kind, a second line of cause `state` after a key, which is said only where a tree of the page is read before the next key (`focus_moves.py`, `sampled_focus`). That is a race of Foresay's own, traced since (#492): the tree held at NVDA's own Tab has the focus where the browser had left it. Why the rest differ is not traced. So a reading takes 24 for now. Counts between 24 and 40 were not tried. No copy was ended for its memory; the most a page took was 0.86 GB on average and 1.7 GB at the largest, which is why a copy books 1 GB under a limit of 2.25 GB. Another processor needs the measurement again.

## The first full pass (2026-12-31)

The 127 development pages in both builds with 24 copies, against the same captures as the pass `owner-19` on `agents`. About 44 minutes from start to end with the build and one measurement that is made once on a computer; `owner-19` took 93. No process was ended at a memory limit.

| build | misses | units in the figure | `owner-19` |
|---|---|---|---|
| 160.0.8195.19 | 42 (99.85%) | 27,396 | 52 |
| 159.0.8154.6 | 46 (99.83%) | 27,083, without page 18527 | 58 of 27,396 |

The code is newer than `owner-19`'s, so the fewer misses are not the computer's. Page 18527 was lost in 159: the browser crashed as it opened the page, which it did again in 2 of 10 tries.
