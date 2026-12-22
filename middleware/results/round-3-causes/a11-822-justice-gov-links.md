# A11-822: justice.gov's 12-13 link misses are content the live page replaced, not a sweep defect

**Verdict: no runtime, sweep or measure change.** A11-689's fresh read of justice.gov (2026-12-18, `a11-689-footer-link-order.md`) matched 65 or 66 of the 78 links in the fleet's first capture (2026-12-15). The reads were days apart, the page's news list
changes between days, and its featured story changes within a single visit. In every read below that was made with the walk the fleet's record was made with and whose misses are known, **each miss is in one of those two places, and every link outside them is matched, in order.**

This file names units by their index in `capture.structure.links` of the fleet's `www-justice-gov-72546381.f1.json` and by their kind. It gives no headline: the repository is public and the headlines are the page's.

## The parts of the page that change

| index | what it is |
|---|---|
| 27-32 | the six headlines of the news list |
| 44, 45, 46 | the featured block, as the fleet's backward pass listed it: a story's heading link, its video frame's links, the channel's link |
| 60, 61, 62, 63 | the same block, as the fleet's forward pass listed it: a video frame's links, the channel's link, the watch link, a heading link |

The block is listed twice because the fleet's sweep went back from the caret and then on (protocol 24). **The two passes hold two different stories** (call them A at 44-45 and B at 60 and 63), so the block changed within the fleet's own first capture. The fleet's
second capture differs from the first at 44, 45, 60, 62 and 63, and holds three stories itself: a fourth at its 45-46, A's video frame at its 61 and B's at its 63. The block rotates.

## The reads

A fresh read is a passive one, a prediction: it fills no evidence field (ADR 0047). No fleet capture was made.

| read | links listed | matched of 78 | missed |
|---|---|---|---|
| round 3's six committed readings, 2026-12-15, after the fleet (`misses.json`) | not in `misses.json` | 74 | 44, 45, 60, 63, each `page moved` |
| dev-loop `pass-0`, both builds, and `pass-0b` on 160, 12-15 20:15-20:37 UTC | 77 | 73 | 27, 44, 45, 60, 63 |
| dev-loop `pass-0b` on 159, 12-15 20:47 | 79 | 75 | 27, 60, 63 |
| dev-loop `pass-1`, both builds, and `pass-1b` on 160, 12-15 21:21-21:42 | 77 | 70 | 27-30, 44, 45, 60, 63 |
| dev-loop `pass-1b` on 159, 12-15 21:52 | 77 | 69 | 27-31, 44, 45, 60, 63 |
| dev-loop `macos-5` and `macos-10`, both builds, by 12-16 02:35 and 12:39 | 77, 79 | 68 | 27-32, 44, 45, 60, 63 |
| A11-689's read, 12-18 | 73 | 65 or 66 | not recorded |
| 12-22, one visit, older walk: the fleet's first story in the block | 79 | 70 | 27-32, 60, 63 |
| the same visit, older walk: the fleet's second story in the block | 77 | 68 | 27-32, 44, 45, 60, 63 |
| the same visit, older walk: a third story in the block | 79 | 68 | 27-32, 44, 45, 60, 63 |
| the same visit, the walk on `main`: the fleet's first story | 57 | 50 | 27-32, 55-76 |
| the same visit, the walk on `main`: either other story | 57 | 48 | 27-32, 44, 45, 55-76 |

- **The news list moves further from the record as the reads get later** (no miss, then 27, then 27-30, 27-31, 27-32), and each of those units has another headline standing in its place.
- **The featured block does not only age.** The one visit of 12-22 was swept at several of its states, and they held three stories, two of them A and B. 44 and 45 are matched only where the tree read showed A.
- **60 and 63 are matched by no recorded read, not even one that showed B.** A read of one tree holds one story, and lists B once, where the backward pass lists the block, in phrases that do not pair with 60 and 63. The fleet lists B there
  only in its forward pass, after A had been listed by the backward one. That the rotation is the whole reason for these two is an inference: no fleet capture of the block holding one story throughout exists among the records read here.
- **The walk on `main` is not a defect either.** Since A11-738 (2026-12-19) the sweep walks as the fleet does from protocol 30. This record is protocol 24, whose forward pass listed the containers' links again under other phrases (55-76).
- **None of these units is in the default figure on `main`.** justice.gov's two fleet captures differ in their links list, so `measure.py` counts the whole list as unstable and leaves it out (`agreement.txt` of each committed reading names it; `misses.json`
  is written with `--include-unstable`, which is why it has these units).
- `pass-9` lists no links on either build: justice.gov was not read there.

### What is inferred

**A11-689's exact 13 misses are inferred, not measured: its recording was not kept.** Ten of them are the units missed on 12-16 (27-32, 44, 45, 60, 63). A featured story with no video would explain the other two or three: taking the video's links out of the
`macos-10` list gives 74 listed and 65 matched, with 13 misses (27-32, 44-46, 60-63), against A11-689's 73 listed and 65 or 66 matched. That is the planning run's calculation, made on 12-22.

## What would reopen this

A link missed under the older walk that is outside 27-32 and the featured block, and is still on the live page under the same name. None was found.

## Reproduce

Run from `middleware/`.

1. **Committed data.** The block under `Acceptance:` in `.acceptance/admin-a11-822-fixmiddleware-justicegovs-link-list-matches-65.md` reads the six `results/agreement-round-3/held-out/*/devtools-*/misses.json`.
2. **Fleet records.** `python3 agreement/round2_records.py unpack results/agreement-round-3 <dir>`.
3. **Kept readings** (on the agents host only). For each `~/.local/share/a11ign/dev-loop/readings/<pass>/<build>/report.json`, with `agreement/measure.py`: `passive_predictions`, then `passive_channels` (its first result) for justice.gov's address,
   `fleet_channels` of the `f1` record, and `matching` of the two `links` lists.
4. **A fresh read.** Playwright's headless Chromium 160.0.8195.19 (`--no-sandbox`, window 1008×729, `--remote-debugging-port`), `runtime/main.py --cdp` with `AE_RECORD`, then open `https://www.justice.gov/`, wait 30 s and send `drain`. Run `runtime/main.py` and `replay.py` with `EMU_DOWNLOADS=~/spikes/announcement-emulator-5661`
   and its `q2/venv` Python. `replay.py` on the recording gives the walk on `main`; for the older walk run it again from a scratch copy of the source (`emu`, `q1`, `q2`, `q3`, `middleware/runtime`) where `sweep_snapshot`'s call of `structure_sweep` passes `leaf_walks=False`. Score each `sweep` record's `lists.links` as in step 3. The page will
   have changed, so the news list will miss and the block's misses depend on the story shown.
