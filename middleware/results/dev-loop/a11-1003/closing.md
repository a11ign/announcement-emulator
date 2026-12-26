# A11-1003: 18170 and 18514, the 19 units

Development figures on seen pages (ADR 0047). Counts, kinds and places only. The captures and their verdicts are in [step 1](step-1.md). Units are numbered as in `owner-11`.

## The fix: pictures a scroll draws and the page keeps

The hero of 18514 draws three pictures as the page is scrolled, under an element the tree at the top has. `with_what_scrolling_shows` added only what is fixed in the window or stands after everything. It now also adds a new part that shows pictures and nothing else, where a tree read at another depth has each of them as the same element at the same place in the document (`predictor/scrolling.py`).

Reach, by `compare_replays.py`, `main` at `2a3e0c07` against the change, over all of `owner-11`'s recordings in both builds (258 pages): **18514 alone differs**, by `graphics` 13 to 15 of its replayed lists (the three pictures). A review then narrowed the check (a part that also holds something the page already has is left out); the recordings that had differed were replayed again with it, with the same result.

## Two readings, both builds

`dev_loop.sh --only 18170,18514 --record`, `owner-11` as before.

| page | before: `owner-11` | reading 1 | reading 2 | missed after |
|---|---|---|---|---|
| 18514 (record replaced in step 1) | 66 of 70 | 145 of 147, both builds | 145 of 147, both builds | `landmarks` 0, `stops` 4 |
| 18170 (record kept) | 68 of 81 | 68 of 81, both builds | 68 of 81 on 160, 67 on 159 | the same 13 units; in reading 2 on 159 also `stops` 2 |

The guard pages (18113, 18137, 18179, 18502, 18510, 18609) gained no miss in either reading. `main` and the change replayed over both readings' recordings give the same for 18170 and every guard page; only 18514 differs. So `stops` 2 of reading 2 and `stops` 4 of 18514 are not from this change.

The pass's table still scores 18170 against its old record, which the verdict kept. So the two readings were also compared with the new pair (`measure.compare`, each capture, both builds): `formFields` and `landmarks` agree in every case. What differs is in the strip of slides (`graphics`, `links`, `lists`, `stops`), the two `off screen` buttons of the prepared capture (`stops` 8 and 9), and `stops` 2 once.

## The 19 units

| page, unit | both readings, both builds | |
|---|---|---|
| 18170 `formFields` 0, 11, `links` 0, `landmarks` 2, `graphics` 3 | agree with the new pair | matched |
| 18170 `graphics` 0, 1, 2, 4, `links` 13, 14, `lists` 2, `stops` 13 | missed | **the boxes differ**: the strip of slides moves on a 4 s timer |
| 18514 `graphics` 12 to 14 | agree | matched, by this change |
| 18514 `landmarks` 4, `links` 46 | agree | matched, by the new record |
| 18514 `landmarks` 0 | missed | **open and unexplained** (below) |

**The proof for the slides: how often two box captures agree with each other on these eight units.** Load ended, buffer rebuilt, NVDA 2026.3.2. A unit is found by its text, so it is counted at its place in a prepared capture, where `links` 13 and 14 are the 37th and 38th links.

| two box captures agree on | timers running (11 captures, 55 pairs: the plan's) | this ticket's new pair | timers held (14 captures, 91 pairs) |
|---|---|---|---|
| `graphics` 0, 1, 2, 4 (each) | 31 of 55 | 0 of 1 | 91 of 91 |
| `links` 13, 14 (each) | 31 of 55 | 0 of 1 | 91 of 91 |
| `lists` 2 | 31 of 55 | 0 of 1 | 91 of 91 |
| `stops` 13 | 24 of 55 | 0 of 1 | 91 of 91 |
| all eight at once | 24 of 55 | 0 of 1 | 91 of 91 |

No rule can match a unit the boxes agree on in about half their pairs, and on every pair once the page's timer is stopped.

## Open and unexplained: `landmarks` 0 of 18514

The boxes say the panel's name in every capture of it (the two new ones and the four old ones). Foresay says the panel's first text. This is not a difference between the boxes. The cause is **not known**. The ticket's Decisions (2026-12-26) let it stay missed.

**Ruled out:**

* The label. The panel is named by a heading inside it (`aria-labelledby`). In every tree of the recording, at the top and scrolled, the heading is there, is not hidden and has text. NVDA's label check (`gecko_ia2.cpp` `getLabelInfo`, 2026.3.2) and Foresay's copy (`standin.py` `_label_visible`) both find such a label visible, so neither would have NVDA always say the panel's name.
* The plan's guess that NVDA built its buffer before the label was drawn: both new captures were read from a rebuilt buffer.

One thing to start from: in the new captures the read-through says the panel's first text where it enters the region, and the landmark list says the name.

**To read first, in the next batch (after pass `owner-12`):**

* The two captures: `capture-host-18514-2570ac86.f1.json` and `.f2.json` under `~/.local/share/a11ign/fleet-records/a11-1003/production-exam-4-nvda-2026-3-2/` on the agents host (named by hash in the round's `host-records.json`). Compare `structure.landmarks` with what the read-through says on entering the region.
* The trees: `~/.local/share/a11ign/dev-loop-a11-1003/readings/pass-3/<build>/batches/pages-002/recording-*.jsonl.gz`, the `snap` rows of 18514 at `pageY` 0 (first, and after the scroll back) and 11102. The panel is the first child of the hero's `region`, with `nameFrom: relatedElement`; its label is the `h2` in `labelledByIx`. A `keep` file holds the recording against the loop's tidy.
