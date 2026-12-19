The macOS-live gap on exam 4 is mostly the live page, not the platform: of Foresay's 418 macOS-live misses on Chromium 160 (359 on 159) in #151's reading, 99 (96) are missed on the Linux frozen copy too, 162 (155) are page drift, 86 (68) are platform or the 70 minutes between the two readings, and 19 (17) are the viewport. Measured again 35 minutes from a Linux live reading (run 50549216925, A11-744), platform is 67 (160, changed: it was 86) and 70 (159, did not change: it was 68) units, 3.2% and 3.3%, nearly all on pages whose tree differs on macOS. allbirds.com is page drift: its live page opens a signup dialog that traps the Tab walk.

# The macOS-live gap on exam 4, split into page drift, platform and the rest (A11-741)

Diagnosis only. Foresay is untouched: every reading below is Foresay at `4ce42a4d4afbcabc05b4b96cf5c106a5e6570139`, the commit exam 4 read. Counts only are committed; no page text, speech, tree or digest file is (ADR 0047). The frozen-copy macOS figure is computed from measured counts, not read, and fills no evidence field.

## What was read

The macOS figure on the frozen copies **cannot be read**: a runner cannot reach the snapshot server and the copies are never published (header of `.github/workflows/production-exam.yml`), and the fleet has no macOS box. So the gap is split by a chain of four readings that changes one thing per link. All four are scored with the exam's own scoring against the same fleet records, so a unit is the same unit in every reading and can be followed along the chain ([`readings.json`](readings.json)).

| id | reading | what changes from the one before |
|---|---|---|
| F-rec | Linux, frozen copy, at the viewport the fleet records say (#151: 92.8% / 92.8%) | |
| F-def | Linux, frozen copy, Foresay's default viewport | the **viewport** |
| L-live | Linux, live site, default viewport | the **page** (copy becomes live site) |
| M-live | macOS, live site, default viewport (#151: 79.8% / 82.6%) | the **platform** |

A miss of M-live takes the cause of the first link at which the unit turns from agreed to missed. A unit that turns from missed back to agreed on the way is a *flip-flop* and counts as noise of the method (10% of the misses on 160, 2% on 159, under the 25% at which the split would be called unsettled). `macos_gap.py chain` does it; its test is `test_macos_gap.py`.

## Units by cause (M-live misses, the figure's own 2066 units on each build)

| cause | Chromium 160 | Chromium 159 |
|---|---|---|
| missed on Linux frozen too (Foresay's own and fleet page state, #151's classes) | 99 (4.8%) | 96 (4.6%) |
| viewport (the exam's setting, not macOS or the page) | 19 (0.9%) | 17 (0.8%) |
| **page drift** (live differs from the frozen copy) | **162 (7.8%)** | **155 (7.5%)** |
| **platform** (L-live agrees, M-live misses) | **86 (4.2%)** | **68 (3.3%)** |
| flip-flop | 42 (2.0%) | 7 (0.3%) |
| not in the figure of an earlier reading | 10 (0.5%) | 16 (0.8%) |
| **misses of M-live** | **418** of 2066 | **359** of 2066 |

By page (160 / 159; every page with a count, full per-build detail in [`units.json`](units.json)):

| page | Linux frozen too | viewport | page drift | platform | flip-flop | not judged earlier |
|---|---|---|---|---|---|---|
| allbirds.com | 5 / 0 | | **108 / 92** | 2 / 0 | 6 / 2 | |
| unt.edu | 15 / 15 | | 13 / 12 | 0 / 2 | 34 / 0 | |
| k-state.edu | 51 / 51 | | 3 / 3 | 4 / 5 | | |
| dallasobserver.com | 1 / 1 | | 25 / 25 | **20 / 19** | | |
| languagetool.org | 5 / 5 | | | **24 / 24** | | |
| parachutehome.com | 1 / 1 | 19 / 17 | | | | 6 / 8 |
| orvis.com | | | | 18 / 0 | 1 / 0 | |
| portlandmaine.gov | | | 1 / 1 | **15 / 15** | | |
| coloradocollege.edu | 10 / 9 | | | | 0 / 1 | |
| mo.gov | 7 / 7 | | | | | |
| pcloud.com | | | 2 / 12 | 3 / 3 | 0 / 3 | |
| tampa.gov | 2 / 2 | | 3 / 3 | | | |
| uc.edu | | | 5 / 5 | | | |
| tacoma.gov | 1 / 1 | | 2 / 2 | | | |
| everlane.com | 0 / 1 | | | | 1 / 1 | 2 / 7 |
| hickoryfarms.com | 0 / 1 | | | | | 1 / 0 |
| ntnu.no | 1 / 2 | | | | | |
| tommybahama.com | | | | | | 1 / 1 |

## allbirds.com (91 of the 118 `unexplained, stops` units)

It is **page drift**. 108 / 92 of its units (160 / 159) turn from agreed to missed between the frozen copy and the live page on Linux, and the first Linux live reading misses 89 of its 91 `unexplained, stops` units as macOS does. Read locally, the stop list shows the cause: on the live page the walk reaches an offers-signup dialog at its ninth stop, focus stays inside it, and every later stop of the fleet's lap is a miss (stops 9 to 97 of 97). The frozen copy opens no dialog and agrees on all but 6 stops. The trees agree with it: the frozen and live trees differ by 16 nodes of 684 (nothing only on the frozen side; on the live side one added button, two short text runs and nine empty containers: a **banner or dialog**, not a product grid, carousel or prices), and one link near the top of the page moves up the order of focusable elements ([`tree-diff.json`](tree-diff.json)). A 16-node difference costs about 90 units because the dialog traps the walk: the size of the drift in units is not the size of the drift in nodes. The window is 1920x1009 on both.

## The 4.3-point spread on 159

It is **not** macOS and not the pages' own state: it is the set of pages. The first fleet run has a reading of allbirds.com and clevelandohio.gov that the second does not; the second has delaware.gov, juneauempire.com, memphis.edu and providenceri.gov that the first does not. On the 18 pages both runs compared, the macOS reading is 85.4% against the first run and 85.3% against the second (0.1 points; on 160, 83.6% and 83.5%). Per page the two agree to a unit on 15 of the 18 pages; mo.gov and dallasobserver.com differ by one unit, and hickoryfarms.com compares 11 units in the first run and 1 in the second. The first run's page set holds allbirds.com (59.1% on 159), the second's holds juneauempire.com (94.2% on 159), and that is the 4.3 points. On 160 juneauempire.com reads 51.4%, so the same page-set shift cancels there (79.8% against 79.7%). Per page figures are in [`spread.json`](spread.json). Whether the bar called "spread" should compare the same pages is filed through `found-on-path.json`.

## Is the platform real?

Yes, in part, and the number is an upper bound. In #151's reading 86 / 68 units (4.2% / 3.3% of M-live's units, over the 1%) are read correctly by Linux live and wrongly by macOS live, (the unit agreed on the frozen copy and on the live page on Linux). They sit on few pages: languagetool.org 24, dallasobserver.com 20, orvis.com 18 (160 only), portlandmaine.gov 15, and a few others.

The measured pair above (35 minutes apart) gives 67 / 70 and agrees. Two things make the earlier 86 / 68 an upper bound.

* M-live was read 1 h 10 min before L-live, so some of it is the live page changing meanwhile. The second Linux live reading (L-live-2, 25 min after the first) shows how much a live page moves in that time on Linux alone: 17 units turn from agreed to missed on 160 and 40 on 159, with 0 and 15 turning back (of 1841). Counting a unit as agreed only where both Linux live readings agree, platform is 81 / 64 units (3.9% / 3.1%); page drift 167 / 159. Both ways it stays over 1%.
* No macOS tree was kept, so the plan's check on the tree (a unit's node present on both sides with different speech, or missing on macOS) was **not made**. What the first pages show, read locally: languagetool.org's macOS reading names different content from both Linux live readings for some headings and links (the page serves content that depends on the visitor's system, which is platform in the sense of the ticket and cannot be fixed in Foresay), portlandmaine.gov's 15 platform units (13 of them headings) are on a page whose Linux frozen and live trees are identical (1226 nodes both, all equal), which points at the macOS reading itself, and orvis.com's 160 misses are `chromium build` class headings and landmarks. A recording of the macOS trees settles which; the workflow now can keep one (below).
* The viewport is not the platform: F-rec to F-def moves 19 / 17 units (0.9% / 0.8%, under 1%), all on parachutehome.com, and the window is 1920x1009 in both F-def and L-live. The default viewport is not the cause of the gap, and reading macOS at the records' viewport would not remove it.

## The macOS figures, measured 35 minutes from the Linux live reading (A11-744)

Run 50549216925 (`record=1`, dispatched by the Owner on #154, 22:41 to 22:49Z) succeeded. All 8 shards uploaded `digest.json`: 160.0.8195.19 shards 1 to 4 hold 8, 7, 7 and 6 pages, and so do 159.0.8154.6's (28 pages for each build). Its macOS live reading is **M-live-2**. It was paired with **L-live-3**, a Linux live reading made for it (23:20 to 23:27Z).

**The pair is not same-moment.** M-live-2 ended 34 min (160) and 35 min (159) before L-live-3 began, against 70 min for #151's M-live. No Linux reading ran at 22:41 and one cannot be made afterwards, and the worker did not push a stamp to start a second macOS run (a run is the person's). The `record: 1` stamp on a side branch is the way to a pair with overlapping times: ask for it if 35 minutes is too far.

| | Chromium 160 | Chromium 159 |
|---|---|---|
| M-live-2 (macOS live) agrees | 82.4% (1734 of 2104) | 82.1% (1728 of 2104) |
| M-live of #151 (earlier reading) | 79.8% (1648 of 2066) | 82.6% (1707 of 2066) |
| L-live-3 (Linux live) agrees | 84.2% (1551 of 1841) | 83.5% (1531 of 1834) |
| **platform** (L-live-3 agrees, M-live-2 misses) | **67 (3.2%)** | **70 (3.3%)** |
| of them: same tree on both sides | 4 | 0 |
| of them: different tree | 63 | 70 |
| page drift | 139 (6.6%) | 145 (6.9%) |
| misses of M-live-2 | 370 | 376 |

M-live-2 compares 2104 units against #151's 2066 (38 units on pages the first macOS reading did not compare), so the two macOS figures are not over the same units. The unit counts of the first macOS reading's 38 extra units are *not judged earlier* in the chain.

**The platform share: did it change?** On 160 it **changed**, down from 86 to 67 units (19, over the Linux live repeat noise of 17). On 159 it **did not change**: 68 to 70 units (2, under the noise of 40). The earlier 86 included some of the 70 minutes between its two readings; the 67 is 35 minutes, and the Linux repeat of this reading (L-live-2 against L-live-3, 1 h 27 min apart) turns 20 units from agreed to missed on 160 and 31 on 159, so the same noise is still inside both counts. Platform stays over 1% on both builds.

**Same tree or different tree.** Nearly all platform units are on pages whose last tree differs between Linux live and macOS live (`tree-diff.json`): languagetool.org 22 (48 nodes only on Linux, 39 only on macOS), portlandmaine.gov 15 (Linux 1226 nodes, macOS 1475, 295 only on macOS: the first readings had called this page's trees equal, which was Linux frozen against Linux live), orvis.com 18 on 160 (the macOS tree holds 57 of the 424 nodes: the page is cut short on macOS, a walk or timing difference on that reading), dallasobserver.com 14 on 159, pcloud.com 3 to 8. Only allbirds.com's 4 units on 160 have the same tree on both sides. So the platform units are content the site serves to a macOS visitor, or a tree that macOS reads differently, and not a walk that differs on the same tree. Three pages (tuftandneedle.com on both builds, everlane.com on 160, hickoryfarms.com on 159) have a macOS digest with far fewer nodes than Linux: a macOS page that did not finish loading.

**The macOS figure on frozen pages (computed from measured counts, not read; it fills no evidence field, ADR 0047):** F-rec (92.8%) minus the measured platform units: **89.9% on 160 (2073 of 2307) and 89.8% on 159 (2071 of 2307)**. The earlier estimate, from readings 70 minutes apart, was 89.0% and 89.9% (2054 and 2073 of 2307, platform 86 and 68).

**Repeat of the macOS reading.** M-live (#151) against M-live-2 over the 2066 units both hold: on 160, 21 units turn from agreed to missed and 84 back; on 159, 69 and 67. The macOS figure moves by more than the platform share between two readings.

## The fix for the loop (A11-740)

Platform units are 3.1% to 4.2% of macOS's units, over the 1% at which the plan names a fix. The fix is not the viewport (under 1%). It is:

1. **Do not read macOS live as a measure of Foresay.** Page drift (7.5% to 7.8%) and the platform column together are what a live reading cannot separate; the loop's development figure should stay on frozen copies (Linux), as it is.
2. (The pair of A11-744 is 35 minutes apart; a run whose times overlap Linux's is still to make.) **Pair every macOS live reading with a Linux live reading made at the same moment, and keep the macOS tree digests** (`record=1`, below), so platform is `macOS minus Linux live` read together and not an hour apart, and each platform unit is told apart as a timing or walk difference or a different tree. This is the first follow-up, filed through `writer-request.json`.
3. Pages whose content depends on the visitor's system (languagetool.org here) belong in the macOS reading's "fleet page state", not in Foresay's figure. Four pages (languagetool.org, dallasobserver.com, orvis.com, portlandmaine.gov) hold 77 of the 86 platform units on 160; three of them hold 58 of the 68 on 159.

## What this change adds

* `middleware/agreement/macos_gap.py` and its test: `chain`, `repeat`, `spread`, `digest`, `tree-diff`.
* `production-exam.yml`: a `record` input (or a `record: 1` line in the stamp). When set, each macOS shard keeps `AE_RECORD`, turns the recordings into a digest on the runner (node counts and 12-digit hashes of `role|name`, window and scroll extent), puts `digest.json` in its one-day artifact and deletes the recordings. The digests are unsalted 12-digit hashes, so a very common name (`link|Home`) can be guessed from one, and a reading with `record` on takes the predictor's clock through the recording, so it is not strictly the same measurement as one without. **First run**: run 50549216925 (A11-744) made all 8 digests; it is started by a person (`gh workflow run production-exam.yml --ref <branch> -f exam=production-exam-4 -f foresay=4ce42a4d4afbcabc05b4b96cf5c106a5e6570139 -f record=1`; a pass is a run whose shards each upload a `digest.json`).
* `unexplained-stops.md` now says how the 118 units split.

## Limits

* One reading of each; the Linux live pair is the only estimate of noise, and it is 25 minutes apart.
* M-live is #151's reading, 70 minutes before L-live. The pair of A11-744 is 35 minutes apart (M-live-2 ended before L-live-3 began), not simultaneous: a workflow run is the person's, and the worker started none.
* L-live compared 18 pages, M-live 20: units of the two pages L-live did not compare are counted as *not judged earlier*.
* The 38 units that F-def's figure holds beyond F-rec's (2345 against 2307) were not run down.
* Exams 1 to 3 are not measured; the same causes plausibly explain their 73–88% live, but this note says nothing of them.

## How each file was made

Under `~/.local/share/a11ign/production-exam-4/macos-gap/` on the agents host (never committed). F-def, L-live and L-live-2 are `production_exam.sh read` readings under their own `FROZEN_HOME`, so #151's readings and scores were not touched: F-def with `FROZEN_RECORDS_DIR=/nonexistent` and its own `frozen_pages.sh serve-start --own`, L-live and L-live-2 with `read live`, all with `SHARDS=2` and `AE_RECORD=<file>-%p.jsonl`; each was scored with `production_exam.sh score` and `units/build_units.py`. Then:

```
python3 agreement/macos_gap.py chain --pages results/production-exam-4/frozen-pages.json --reading F-rec=<units.jsonl>@frozen --reading F-def=<units.jsonl>@frozen --reading L-live=<units.jsonl>@live --reading M-live=<units.jsonl>@macos
python3 agreement/macos_gap.py repeat --pages ... --first <L-live units.jsonl>@live --second <L-live-2 units.jsonl>@live
python3 agreement/macos_gap.py spread --work <score/macos/work/held-out> --build 159.0.8154.6
python3 agreement/macos_gap.py digest <recording>... --out <digest.json> --pages <frozen-pages-real.json>   # then tree-diff <F-def digest> <L-live digest>
```

`units.json` holds the three `chain` runs (the first live reading, the second, and both agreeing), the two-reading chain, `repeat` and the estimate (`estimate_frozen`, tested). `spread.json` is `spread` for both builds; `tree-diff.json` is `tree-diff` for both builds.

A11-744 (the pair of the section above): a Linux live reading, `EXAM=production-exam-4 FROZEN_HOME=<own home> SHARDS=2 AE_RECORD=<dir>/L-<build>-%p.jsonl production_exam.sh read live <build>`, for 160 (23:20:20 to 23:23:54Z) then 159 (23:23:55 to 23:27:20Z); run 50549216925's 4 shards of each build merged with `merge_shards.py`, then `production_exam.sh score` and `units/build_units.py`, `macos_gap.py chain` with F-rec, F-def, L-live-3 and M-live-2, `repeat`, `digest` of the Linux recordings and `tree-diff` of each page's Linux digest against its macOS digest. They are under the key `measured_pair_35_min_apart` of `units.json` and `tree-diff.json`, and in `readings.json`. The artifacts of run 50549216925 were saved to `~/.local/share/a11ign/production-exam-4/macos-gap/run-50549216925/` (never committed).
