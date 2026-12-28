# Our reader against guidepup on every development page (A11-1050)

The user wants "100%" before any box is switched from guidepup to our own reader. No box is switched by this comparison: the user decides on its report.

## Part 1: the design and the rules

Written before the first capture job of this comparison, and not edited after it. The tool is `middleware/agreement/two_readers/`; the pages, batches and reader order are in `middleware/results/two-readers-a11-1050/design.json`. No result is in this part.

### The captures

* **Pages:** every page `frozen_pages.sh check-pages` counts, 129. 127 are compared. 18129 and 18149 failed in every capture of the current records (a JavaScript alert, a `beforeunload` dialog): one capture a reader, reported apart.
* **Body:** that of the current records, `--steps 600 --probe typing,dialog`, with `screenReaderBackend`, `reuseScreenReader: false` and `reuseBrowser: false`, and `frozenPage: {}` for 18115 and 18149 only. Timers are not held.
* **Three captures a reader a page**, in batches of up to nine pages. A batch is two jobs, one a reader, with `--passes 3 --all-at-once` on the same boxes, so both readers read a page on the same three boxes at about the same time. Which reader goes first changes with every batch. 18115 has a body of its own, so it is a batch of its own.
* **The pilot** is the first batch: 18506, 18514, 18662, 18160 and 18101.
* **Fleet:** parts of at most five batches. At least two reachable boxes stay free for other tickets. Boxes 2 to 5 stay off. One worker release and one build of our NVDA for all of it: captures made before a change of either are not mixed with those after it.

### Which captures count

| check | read from |
|---|---|
| it succeeded, on the trial's worker code, NVDA 2026.3.2 and the Edge the job's manifest names | the record and the manifest |
| it started clean | `cleanStart`: `screenReader` and `browserProfile` are both `new` |
| its load ended and it is the right page | `load_state.py`; the page server's log (`served_by.py`), the same answer for every capture of the page; the spoken title of the current record |
| guidepup: the frame key was really pressed | `observed.frames` asked, no `deadline` stop; a `budget` stop counts only if a step was taken |
| not read through UIA | a UIA read is a failed capture; for ours, `documentReadThrough` names only `virtualBuffer` |

A capture that does not count is listed with the reason and gets one second try on the same box. A page whose guidepup capture still has no frame sweep is read again by both readers with `maxMs: 480000`, and only those captures are then its own. A page without three counted captures a reader is `not compared`, by name.

### What is compared

The measure's channels (title, Tab stops as their first lap, field, typed and the seven lists) as `measure.fleet_channels` reads them, the transcript, and the answers of `focusContext`, `focusReveal`, `routeChange` and the Escape probe, field by field. A unit is one phrase and which occurrence of it this is in its channel. For Tab stops the order counts too, as in `measure.stop_order`. Units are numbered from 0 in the order of the list most captures have.

### How a difference is sorted

The first row that fits decides.

| class | rule |
|---|---|
| not asked of both | a sweep, probe or read-through of the channel ended on its deadline, or a probe was skipped for lack of time (the worker's other reasons for not asking are not cuts). A cut channel that said nothing at all still stands as one unit. Where one reader's did and the other's did not, the slower reader is the cause. Where both did, it is counted here too: a cut sweep is never called alike |
| alike | every counted capture of both readers has the unit |
| the page | captures of the same reader disagree on the unit |
| candidate | each reader agrees with itself, and the two differ |

**Every candidate page is read again**, three more captures a reader. A unit still separated 6 against 6 is `caused by a reader`.

**A difference in how often** would hide under "the page". For each channel, over the units classed `the page`, the sum of how far apart the two readers' counts are is set against the same sum with the readers' labels swapped within each page and box (20,000 draws, seed 1050). At a chance of 0.01 or less, that channel's varying units are not put down to the page until a cause is found.

A page is `apart` where a unit is a candidate or caused by a reader, else `cut by the clock`, else `varies` where the page moved, else `alike`.

**Causes** are then named, grouped by rule and not by page: the place in NVDA 2026.3.2's source, and the place in guidepup's or our reader's source that makes the words differ. Each group is one of **ours is wrong**, **guidepup is wrong**, or **unexplained** (counted beside "ours is wrong" and never as alike). The report may say "no difference caused by our reader" only where "ours is wrong" and "unexplained" are both zero and all 127 pages were compared.

### Foresay's records, from the same captures

1. The three units first: 18506 stop 6, 18514 stop 4, 18662 stop 1, and the `level 1` units of 18160 and 18101. NVDA says the level first where it differs from the last one it spoke (`speech/speech.py:2187`).
2. The nine units of A11-1028: 18164 `links` 53, 18166 `formFields` 0, 18519 `formFields` 19, 18521 `landmarks` 6, 18602 `graphics` 3, 18627 `links` 52, 18679 `stops` 38, 18712 `frames` 1 and `landmarks` 1.
3. The ceiling: how many units differ between two counted captures by the same reader.
4. The units to replace, on the compared pages: those every counted capture agrees on and the record does not have (changed, missing or added), grouped by what was left over. The tool names the tree level by itself; a remembered caret position, a probe that moved the focus before the Tab walk and a reload by NVDA+F5 are named by hand, and the rest is `not known`.
5. Consent banners: named if A11-1084 has settled its rule by then, else said to be open.

No record is replaced. The report says what would change and by how many units.

### The commands

From `middleware/agreement`:

```
python3 -m two_readers design <design.json> [--jobs <dir> --bind <address> --boxes <names> --trial <package@version>]
python3 -m two_readers check   <jobs dir> --code <worker code> --homes <page home> ...
python3 -m two_readers compare <jobs dir> --code <worker code> --homes <page home> ... --out <report.json> --detail <words.json>
python3 -m two_readers records <jobs dir> --code <worker code> --homes <page home> ... --out <records.json> --detail <words.json>
```

`--out` names a unit by port, channel and number and holds no page text. `--detail` holds the words and stays on the host (ADR 0047).

### Tried on captures that are no result

Before any job of this comparison, the tool was run on the 36 captures of eight A11-1046 jobs on 0.33.1 (another body; our add-on there names no document API, so that one check was left out for the trial). It read all of them. It is a test of the tool, and no figure of it belongs to the comparison.
