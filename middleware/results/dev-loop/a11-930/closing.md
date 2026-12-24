# `clickable` that NVDA did not say: the records, not the rule (A11-930)

Development pages, SEEN: no figure here is a production figure and none fills an evidence field (ADR 0047). Counts, ports, causes and control names only. 2026-12-24.

## Result

The misses of 18653 (18) and 18538 (5) were of their **fleet records**. Worker 0.26.0's NVDA said no `clickable` of listeners these pages add as they load; the current worker's says it. The predictor is unchanged: the rule of A11-909 is right for both pages. Their records are replaced, whole page and both passes.

## Cause

| page | when the listeners are added (local Chromium 159, [`probe_listeners.mjs`](probe_listeners.mjs)) | what was found |
|---|---|---|
| 18653 | six `article`s, between `DOMContentLoaded` (477 ms) and `load` (949 ms), by the page's own module | today's NVDA says `clickable` on them |
| 18538 | `div`s that hold one link each, **after** `load` (742 ms), at about 1,050 ms, by the TikTok pixel script | today's NVDA says `clickable` on them |

No one time against `load` separates what the old records said from what they did not. A11-923 measured why: the current worker has NVDA refresh its buffer after the navigation, so it holds what the page added in its first seconds; worker 0.26.0 built it once, as a new window opened, at a moment that was not established.

**NVDA's source was not read again.** The rule kept is `keep_read_actions`, whose source reading is A11-883's.

## The captures

`--passes 2 --steps 600 --probe typing,dialog`, label A11-930, NVDA 2026.3.2, Edge 156.0.4314.42, Windows build 26300.9711. Copies of the pages' own snapshots, served on 19NNN and renamed to 18NNN.

| job | pages | worker (as each record says) | what is kept |
|---|---|---|---|
| `fj-20261224T105526Z-0a85d6` | 18653, 18538, 18706, 18139 (the last two as controls) | 0.30.0, code `8f13ea1a2968b657`, protocol 50 | 18538, both passes |
| `fj-20261224T112452Z-3e75a6` | 18653 again, on `a11y-worker-10` and `a11y-worker-11` | code `e0750baae1d7c498`, protocol 52 | 18653, both passes |

**18653's records are of a newer worker than the fleet's pin.** The two boxes then ran a trial of a newer release (A11-932 moves the fleet from 0.30.0 to 0.30.7; protocol 52 is 0.30.7's), although the job's `manifest.json` lists 0.30.0's code for them. The finding does not rest on it: the first job's 0.30.0 captures of 18653 also held 42 `clickable` strings in each pass.

18653's first pass of the first job ran on `a11y-worker-12` with Edge's "Restore pages" window: that title replaced the page's, so the page was not comparable. Both of its passes were captured again.

Strings of a record that hold `clickable`, each pass, old then new: 18653, 0 then 42; 18538, 23 then 38; 18706, 39 then 42.

## Before and after

The same recordings of pass `owner-4` (`1051bbe`), the same predictor. Old records are the pass's own reading; new records are a replay. Agreed units of units in the figure:

| page | 159 old | 159 new | 160 old | 160 new |
|---|---|---|---|---|
| 18653 | 205 / 223 | 222 / 222 | 205 / 223 | 222 / 222 |
| 18538 | 161 / 166 | 165 / 165 | 161 / 166 | 165 / 165 |

The other listed pages and every other saved page of the pass: no count moved. The one page not compared is 18149, which has no fleet reading on either side.

Each replaced page has one unit fewer in the figure with its new records. Its recorded Tab walk ends one stop earlier: the old walk's last entry, the return to the skip link, is not in the new one. That this is the missing unit is an inference.

## The other pages

| page | misses | cause |
|---|---|---|
| 18706 | 1 (both builds) | the old record: today's NVDA says `clickable, Contact Sales, link` in both passes of the first job. Not replaced (the plan allows 18653 and 18538 only) |
| 18663 | 4 (159) | listeners added as the page loads. In 159 Foresay's second tree was still loading, so what was gained after it is said; in 160 that tree had loaded, so it is not. Not captured again: that today's NVDA says these is **not established** |
| 18157 | 1 | listeners gained between a tree read while loading and the next. Not captured again, not established |
| 18114 | 1 | nodes that arrive with their listeners after the first tree. Not captured again, not established |
| 18686 | 1 | nodes that arrive with their listeners (159), or gain them after a tree read while loading (160). Not captured again, not established |

For the last four, what was ruled out is a change to the predictor's rule: a size rule and a time against `load` do not separate what NVDA says from what it does not (above, and the plan's findings), and the rule is right for 18653 and 18538. What is left to find out is whether today's NVDA says these words, which only a capture tells.

A recapture of these five is asked for as a follow-up.

## The 11 the ticket lists as said by NVDA only

None is a `clickable` miss. In `owner-4` on 159 both texts of each are identical and its cause is `order`: Foresay told nothing at that Tab stop, and the scorer matched the fleet's stop with the same words elsewhere in Foresay's walk.

| page | stops | cause |
|---|---|---|
| 18107 | 15, 21, 77 | a tree takes longer to read than the walk takes to press Tab ([`../a11-909/step-1.md`](../a11-909/step-1.md)) |
| 18108, 18125, 18139/home.html, 18156, 18706 | 7, 15, 7, 0, 0 | the stop is told out of its place; why its Tab was silent is not established. 18156's is also marked page drift (a dialog) |
| 18160 | 3, 24 | the same, not established |
| 18685 | 75 | the same, not established |

Fixing the Tab order is separate work.

## A test

[`../../../runtime/test_a11_930_clickable.py`](../../../runtime/test_a11_930_clickable.py) holds the kept rule on 18653's shape, and that the two pages' records say `clickable`. Its two record tests fail on the old records.
