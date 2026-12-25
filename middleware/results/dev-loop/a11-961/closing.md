# A11-961: nine suspect pages captured again

Development figures on seen pages (ADR 0047). Counts and short quotes only.

**18706 and 18170 are replaced. 18657 is not:** the rule said to replace it, and the ticket's Decisions (2026-12-25, "On #314") keep its stored recording, "stays, cause open". That is a **defect of the rule**, not the rule's own verdict:
its void definition let a page that did not draw count, and a pair of such captures agreed with each other.

**Was 18170 read before its scripts ran?** Partly. In the stored captures the lists were read before the header's script had changed the search hint, and the Tab walk after it: they say both "Search Walmart", the
hint of the page as served, and "Search everything at Walmart online and in store", the hint Foresay reads. Both new captures say only "Search Walmart", from start to end. So the rule replaces the stored pair
with one that is further from what Foresay reads. Why the script's change never showed in the new captures is not established. The missing footer is not evidence either way (A11-942).

## The verdicts

`recapture_verdict.py`, committed in `0f56d8d` (2026-12-25T05:09:07Z) before the first job was submitted (05:11:36Z) and its code not changed until the ticket's Decisions added a void rule, below. The table is what that committed rule said.

| page | verdict | strictly | units | unsettled | settled differences | new captures on boxes |
|---|---|---|---|---|---|---|
| 18170 | **replace** | replace | 89 | 0 | 26 | 6, 13 |
| 18663 | varies | varies | 142 | 141 | 129 | 10, 13 |
| 18157 | varies | varies | 170 | 17 | 2 | 13, 10 |
| 18686 | stays | varies | 321 | 13 (4.0%) | 0 | 13, 6 |
| 18706 | **replace** | varies | 268 | 6 (2.2%) | 123 | 10, 13 |
| 18114 | varies | varies | 334 | 167 | 0 | 10, 13 |
| 18606 | varies | varies | 202 | 197 | 19 | 13, 8 |
| 18125 | no verdict | | | | | pass 2 void twice |
| 18657 | **replace** | replace | 118 | 0 | 275 | 10, 13 |

Two verdicts rest on the 5%: 18686 and 18706.

* **Replaced:** 18170, 18706.
* **Stays, cause open:** 18657, by the ticket's Decisions and against the table above.
* **Stays, and its misses are Foresay's to mend:** 18686.
* **Varies, stored pair kept:** 18663, 18157, 18114, 18606.
* **No verdict, stored pair kept:** 18125. Pass 2 on box 10 read an empty page titled with its address; the second try on box 8 failed with NVDA running and not speaking.

**Two "varies" rest on one empty capture each.** 18663's pass 1 (box 10) and 18606's pass 2 (box 8) are `done` with the page's title and almost nothing else (18663: no heading and no link; 18606: no heading,
6 links). The void definition committed before the captures did not name an empty page, so they count in the table. The void rule added afterwards is below. 18663's other new capture also differs from the stored pair (38 links in the page against 56).
On 18114 the capture that differs is pass 1 (box 10); pass 2 differs from the stored pair in one landmark.

## What state the captures the rule named were in

"Served" is the page's HTML without its scripts. "Foresay" is its own load in `owner-6`, after scripts. Heading and link counts are the browser's at the capture's load.

| page | stored captures | new captures | served | Foresay |
|---|---|---|---|---|
| 18170 headings / links | 1 / 20 | 1 / 22 | 1 / 68 `<a>` | 1 / 43 |
| 18706 headings / links | 20 / 116 | 19 and 23 / 109 | 73 / 322 | 20 / 116 |
| 18657 headings / links | 82 / 171 | 7 / 35 | 7 / 77 | 82 / 171 |

* **18170:** see above. The new captures' carousel also reads "Pause carousel" where the stored one's lists read "Play carousel", and `clickable` is gone from the main landmark.
* **18657:** the stored captures hold the page **after** its scripts had drawn its content, and agree with Foresay's counts. The new ones hold the served page's 7 headings. The stored pair is kept.
* **18706:** the stored Tab walk has 25 stops and the new ones 111. The stored captures say "menu button, collapsed, sub Menu" where the new say "button, collapsed". Why the stored walk ended early, and why the
  menus are read differently, is not established. The worker changed from 0.26.0 to 0.30.7 between the pairs, so part of the difference can be the worker's.

**The spare port is not the cause.** The exam-5 pages were served on 196NN and renamed. A local headless Chromium reads 18657 with the same 7 headings on 19957, on 18657, and from another run's server on 18657.
That local load disagrees with `owner-6`'s 82 headings, which is not explained. All nine served hashes equalled `owner-6`'s before the jobs were submitted. 18170, served by the shared service on its own port,
shows the same kind of less-run state.

## A capture of a page that did not draw is now void

The ticket's Decisions, for any later recapture: a capture with under half of the headings and links that the stored pair and a Foresay reading agree on is void. `recapture_verdict.py` does this now (`under_half_reason`), and needs `--foresay <report.json>`.
It counts headings and links together, as the units both stored captures and the reading have. Run on this ticket's captures with `owner-6`'s readings:

| page | agreed headings and links (159 / 160) | pass 1 holds (159) | pass 2 holds (159) | under this rule |
|---|---|---|---|---|
| 18657 | 77 / 77 | 2, void | 2, void | no verdict |
| 18663 | 61 / 63 | 0, void | 31 | no verdict |
| 18606 | 60 / 60 | 60 | 0, void | no verdict |
| 18114 | 65 / 65 | 28, void | 65 | no verdict |

The other five pages get the same verdict as in the table above, 18170 and 18706 among them. With no verdict the stored records stay, as they do for these four today. 18663's pass 2 is one unit over half. No new capture was made.

## Why 18657 draws 7 headings now: not found

One local load with every error logged, then the saved page's files, the boxes' capture logs and the page server's request log. No further load: the ticket's Decisions allow one.

* **Not missing files (A11-963):** no script, style or data request got a 404. Eight images did, and the snapshot holds none of them on any host.
* **Not different bytes from the server:** Foresay read the page at 03:48Z on 2026-12-25 in `owner-6`, with 82 headings, and the hash of what the server served it (`served.json`) is the hash for these captures, which began after 05:11Z.
* **What the load shows:** the page reports no script error and draws 7 headings, though its HTML holds the text of many of the others. Requests to hosts outside the snapshot are refused by the page's content policy, as on every saved page.
* **Not a script a box missed:** both boxes were sent all 23 scripts the page names for a current browser, within 2 seconds.
* **The boxes' page never finished loading:** both new captures of 18657 log `pageLoadTimedOut` (no load event in 30 seconds). The stored pair, on 2026-12-22 with worker 0.26.0, loaded at once, showed the same 7 headings at first and 82 later.
* **Still open:** what keeps the load event pending on a box, and why the content never draws. The timeout is not a full explanation: my local load fired its load event and drew 7 headings too.

**The load timeout is not only 18657's.** 16 of the 18 new captures of the nine pages log it, 18170's (served by the shared page server) and 18706's among them. None of the 76 stored exam-5 captures does, and neither do the 70 other captures by this worker version that I found on the host (other pages, so not a controlled comparison).
So the new captures that replaced 18170 and 18706 were also read on pages that had not finished loading. The ticket's Decisions on those two were made without this.

## The score

Replayed from `owner-6`'s recordings at `27c762493c`, no browser and no new reading, on two copies of that commit: one with its own records ("before"), one with the three records pairs the rule named packed into its archives
("after", kept on the host). 18657 is then taken from "before", as its stored records stay: a page's score depends on its own records and reading alone. In each copy:

```
atomaut budget run --name=replay-pass -- sh middleware/agreement/replay_pass.sh <out> --only 18170,18663,18157,18686,18706,18114,18606,18125,18657 --recordings ~/.local/share/a11ign/dev-loop-owner-1222/readings/pass-owner-6
```

Each side is its own copy's AFTER column. "Before" gives `owner-6`'s counts for all nine pages. No other page moved: the 88 guard pages score the same, and no page's predicted words differ between the two replays.

Misses (units in the figure), before -> after:

| page | 159.0.8154.6 | 160.0.8195.19 |
|---|---|---|
| 18170 | 13 (81) -> **24** (89) | 13 (81) -> **24** (89) |
| 18706 | 2 (180) -> **44** (262) | 2 (180) -> **44** (262) |
| 18657 (not replaced) | 3 -> 3 | 4 -> 4 |
| 18663 | 4 -> 4 | 2 -> 2 |
| 18157 | 2 -> 2 | 2 -> 2 |
| 18686 | 13 -> 13 | 4 -> 4 |
| 18114 | 2 -> 2 | 2 -> 2 |
| 18606 | 1 -> 1 | 1 -> 1 |
| 18125 | 3 -> 3 | 3 -> 3 |
| nine pages, agreed of units | 1919 of 1962 -> 1956 of 2052 | 1929 of 1962 -> 1966 of 2052 |

The whole set is `owner-6`'s total with the nine pages' units exchanged:

| build | before | the sum | after |
|---|---|---|---|
| 159.0.8154.6 | 27262 of 27486 (99.2%) | 27262 - 1919 + 1956 of 27486 - 1962 + 2052 | **27299 of 27576 (99.00%)** |
| 160.0.8195.19 | 27286 of 27486 (99.3%) | 27286 - 1929 + 1966 of 27486 - 1962 + 2052 | **27323 of 27576 (99.08%)** |

Coverage: 27486 of 27867 fleet units in the figure before (98.6%), 27576 of 27953 after (98.7%), in both builds.

Both replaced pages got worse. On 18706 more of the page is now in the figure (the longer Tab walk), and worker 0.30.7's words differ from Foresay's on `clickable` and `opens dialog`. 18170's new
captures show less of the page than Foresay reads.

## The jobs

Worker 0.30.7 (code `e0750baae1d7c498`), NVDA 2026.3.2, Edge 156.0.4314.42, Windows 26300.9711; `--passes 2 --steps 600 --probe typing,dialog`.

| job | pages | boxes | result |
|---|---|---|---|
| `fj-20261225T051136Z-16b5a3` | 18170, 18157, 18114, 18125 | 10, 13 | 1 failed: 18170 pass 1 (NVDA in focus mode after the dialog probe) |
| `fj-20261225T051137Z-0d6530` | 18663, 18686, 18706, 18606, 18657 | 10, 13 | 2 failed: 18686 pass 2 (focus mode), 18606 pass 2 (calming style not applied) |
| `fj-20261225T061156Z-178805` (second tries) | 18170, 18125 | 6, 8 | 1 failed: 18125 (NVDA not speaking) |
| `fj-20261225T061156Z-350f93` (second tries) | 18686, 18606 | 6, 8 | none failed |

Void captures: 18170 pass 1, 18686 pass 2, 18606 pass 2 and 18125 pass 2 (empty page). Each had one second try.

## Where the replaced records are

On the agents host, `~/.local/share/a11ign/fleet-records/a11-961/<round>/`, one copy. `host-records.json` in each of the two rounds names them by SHA-256. A missing or different file ends the run and names it. 18657's two new records are there too, named by neither file.
Tests that run where the files are absent set `AE_COMMITTED_RECORDS_ONLY`, which reads the archive alone and says so.
