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

## Part 2: results

Captured 2026-12-28. Page text is not quoted (ADR 0047): the words are in the run's detail files on the host. The committed figures are in `middleware/results/two-readers-a11-1050/` (`report.json`, `records-report.json`, `captures.csv`).

### Where it stands

**The two readers do not give the same answers on every page.** 86 units on 19 pages separate them six captures against six. 8 of those are ours being wrong, 78 are unexplained, and none is shown to be guidepup's. Part 1 counts unexplained beside "ours is wrong", and 4 pages were not compared, so "no difference caused by our reader" cannot be said.

| Pages (of 127) | Count |
|---|---|
| alike | 43 |
| varies (only the page's own movement) | 38 |
| cut by the clock | 23 |
| apart | 19 |
| not compared | 4 |

* **Apart:** 18109, 18111, 18123, 18132, 18133, 18141, 18166, 18170, 18176, 18180, 18182, 18503, 18509, 18511, 18606, 18632, 18633, 18657, 18708.
* **Not compared:** 18164 and 18706 (two guidepup captures), 18527 and 18654 (two of ours).
* **18129 and 18149** were captured once a reader and are apart from the 127, as Part 1 says.
* **Units:** 48,525 alike, 994 the page, 376 not asked of both, 86 caused by a reader, 0 left as candidates.
* **Cut by the clock:** all 376 units were lost on guidepup's side and none on ours (`routeChange` 256, `graphics` 46, `focusReveal` 36, `focusContext` 33, others 5). The slower reader is the cause.
* **Seconds a page**, median over 129 pages of each page's median capture: guidepup 350, ours 170.

### The pooled test: a difference in how often

| Channel | Chance | Verdict |
|---|---|---|
| `stops` | 0.0045 | not put down to the page by the test; cause found for most of it |
| `transcript` | 0.00005 | **not put down to the page**; cause not traced |
| the other 13 | 0.12 to 1.0 | put down to the page |

* `stops`: about 600 of 706 (the differences in count that the test sums) is one guidepup capture of 18662, which caught a sign-in popup open at the start and so shifted every Tab stop. That is the page.
* `transcript`: the largest shares are on 18657, 18170, 18608, 18521 and 18153. Their varying units stay unexplained.

### Causes

**The rule behind most of them.** guidepup 0.41.1 silences NVDA with Control, and waits until it stays quiet, before every key (`NVDAClient.js`, `#stopReading`). Our reader does that before Enter only (`own-nvda/session.ts`, `act()`), not before any other key (`press()`), and a browse-mode step ends as soon as NVDA's script is done (`settle()`). So ours moves on, or asks, sooner after the page last changed: about 0.15 s a line against 0.37 s on a line-by-line read. Line numbers and names are worker 0.35.2 and NVDA 2026.3.2.

| Cause | Pages and units | Units | Who | How sure |
|---|---|---|---|---|
| A figure counts up for 2.5 s after scrolling into view; ours reads it during the count | 18111 `transcript` 66, 80 | 2 | ours is wrong | the page's script was read |
| A graphic is missing from our line-by-line read, though our own graphics sweep lists it; NVDA renders a named graphic as text (`gecko_ia2.cpp:1257`) | 18141 `transcript` 101, 158 | 2 | ours is wrong | inferred: ours passed before the graphic reached NVDA's buffer |
| Escape probe: the focus is asked for right after a reload, about 1 s after it (guidepup about 6 s). Ours lacks `off screen`, which NVDA says only when asked (`processAndLabelStates.py:67`, `globalCommands.py:2966`) and which our own next answer has | 18133 `escape` 2, 3; 18182 `escape` 2, 3 | 4 | ours is wrong | both readers' timings |
| The same state, `off screen`, on eight Tab stops that only guidepup's answers carry | 18633 `stops` | 16 | unexplained | likely the same rule; not traced |
| Figures that change, as on 18111 | 18632 `transcript`, 18708 `transcript` | 8 | unexplained | likely; scripts not read |
| Advertisement slots that ours hears and guidepup, reading later, does not; the line after each then begins by leaving the grouping | 18176 `transcript` | 24 | unexplained | one thing at about ten places |
| Content that arrives, rotates or runs with time: a popup, a promotion, widgets, a count, a video, a late click handler | 18166 `stops`, `escape` (10); 18170 `stops` (2); 18503 `transcript` (5); 18509 (1); 18511 `stops`, `transcript` (2); 18606 `stops` (2); 18657 (1) | 23 | unexplained | read from the words of each unit; no script read |
| The page types its search placeholder one character at a time, for ever; ours asks sooner | 18109 `field` 0 | 1 | unexplained (neither reader is wrong; Part 1 has no class for that) | the page's script was read |
| Route-change probe: after Tab on the new view, guidepup hears the document and ours a button | 18132 `routeChange` 5, 8 | 2 | unexplained | not traced |
| Form-field sweep: ours also met a carousel button while it was enabled; the page enables it from the scroll position | 18123 `formFields` 37 | 1 | unexplained | why only ours met it is not traced |
| Link sweep: ours lists 22 links where guidepup lists 29, among them a code editor's language choices | 18180 `links` | 3 | unexplained | not traced |

The sum is 86. Nothing is fixed on this ticket.

### Refusals

41 of 942 captures did not count. 36 of them read Edge's toolbar notice in what the comparison reads: **guidepup 28, ours 8**. Each got at most one second try, on the same box except the three under "Where the run departed from Part 1". No guidepup page lacked its frame sweep after a second try, so none was read with `maxMs`.

### Foresay's records, from the same captures

No record is replaced.

* **The three units** (18506 stop 6, 18514 stop 4, 18662 stop 1): every capture of both readers says other words than the record, with the level first in all but one guidepup capture of 18662.
* **The `level 1` units of 18160 and 18101:** as the record says, except 18160 stop 24, where every capture of both readers says other words with the level first.
* **The nine units of A11-1028:** eight are as the record says in every capture. 18164 `links` 53 is on a page that was not compared.
* **The ceiling**, units that differ between two captures by one reader, on average: guidepup 425, ours 292 (in any pair: 688 and 539).
* **Units to replace:** 960 on 116 pages. 3 are the tree level; **957 are `not known`**: a caret position, a probe that moved the focus and an NVDA+F5 reload were not told apart by hand. `routeChange` 222, `transcript` 201, `stops` 155, `escape` 145, `focusReveal` 82, others 155.
* **Consent banners:** A11-1084 is done and found the boxes' records of its banner pages right, so no record is marked dirty for that.

### Where the run departed from Part 1

* **Boxes.** The run used eleven boxes (6 to 16), on the owner's decisions of 2026-12-28; at times none of the reachable boxes was left free, where Part 1 keeps two. Later batches were single-pass jobs on one box.
* **Rereads** of candidate pages took their three new captures a reader from one box, not three, with both readers of a page on that box.
* **Three second tries** were not on the same box: 18180 (both readers) and 18706 (guidepup) were tried on box 16 after boxes 10 and 14 were given back.
* **One job was mine to discard from the figures:** two captures submitted without the page's path (they loaded a 404). They are kept and listed as void.
* **18110** has one guidepup capture more than three, from a job cancelled while it ran.
* **The tool was changed after Part 1:** a later pass on one box is not taken for a retry (`--retries` names the retry jobs); a capture that read Edge's notice is refused and counted by reader (the owner's decision); a capture a cancelled job never started is not a failed capture.

### Every capture, and the boxes

* 942 captures and the 2 void ones are kept in the host's fleet records, and `captures.csv` lists each with its SHA-256, job, port, reader, box, worker version and code (none for the 5 captures that failed), and add-on build (run 52179708849). The file names are without the page server's address.
* All boxes used were put back: add-on removed, a deploy without `--trial`, each read back on the manifest and its trial record cleared. At 17:00Z boxes 6 to 9, 11 to 13, 15 and 16 served worker code `e0750baae1d7c498`. Boxes 10 and 14 were put back at 15:21Z and are since on another ticket's trial.

### What is left to decide

* Whether our reader should silence NVDA and wait before every key, as guidepup does. It is the rule behind the 8 units that are ours, and it would cost part of the time saved.
* Whether a difference that the page's own movement explains may be given a class of its own. Part 1 has none, so it counts as unexplained.
* Whether any box is switched. These figures do not decide it.
