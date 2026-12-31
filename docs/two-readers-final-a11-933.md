# Our reader and guidepup, the last comparison before a switch (A11-933)

Taken 2026-12-29 to 2026-12-31 on a11y-worker-6 to 16, with NVDA 2026.3.2 and Edge 156.0.4314.42. It asks one thing: does our reader make NVDA say something else than guidepup does, on any development page that can be compared?

**No difference found is shown to be our reader's.** 42 announcements on 11 pages still separate the two readers after at least six captures by each. All have an answer: 37 rest on earlier runs' captures and 5 are inferences, named below.

## What was compared

* **Pages:** 127 of the 129 development pages. 18129 and 18149 are left out, as the two readers began in different states of the page.
* **Captures:** 1,148. Ours are 426, all with worker 0.45.0 and the add-on with the freeze fix. guidepup's are 722, with workers 0.39.12, 0.41.0 and 0.45.0. 42 of guidepup's and none of ours do not count, because they read Edge's toolbar notice.
* **Rule:** `two_readers` as in [A11-1050](two-readers-a11-1050.md). A unit that separates the readers in three captures each is read three more times by each, and is `caused by a reader` only if it still does.

## The result

| Units | Count |
| --- | --- |
| alike | 42,034 |
| the page's own movement: one reader differs from itself | 8,804 |
| not asked of both | 351 |
| caused by a reader, by the rule above | 42 |

| Pages | Count |
| --- | --- |
| alike | 50 |
| only the page moves | 40 |
| cut by the clock, on guidepup's side | 26 |
| apart | 11 |

49 units were flagged before the rereads. 8 of them fell to the page's movement and one was added (18170 `transcript` 49).

**How often** a varying unit is said does not differ between the readers beyond the rule's line of 0.01 in any channel. The lowest are `routeChange` 0.044 and `transcript` 0.050.

## The 42

Each is in [`units.csv`](../middleware/results/two-readers-final/units.csv). `caused by a reader` is the rule's name for a steady difference. It does not say which reader is right.

| Answer | Units | Pages |
| --- | --- | --- |
| The page's time: our reader is faster and meets a moving part at another moment | 28 | 18176 (19), 18166 (3), 18170 (3), 18708 (2), 18657 (1) |
| guidepup's: a count read part way | 5 | 18632 (3), 18111 (1), 18708 (1) |
| guidepup's: its bare Control before a key | 5 | 18654 (3), 18606 (2) |
| Late speech that only our reader keeps | 2 | 18111 |
| guidepup's: words the page says by itself, given as the answer to Escape | 1 | 18164 |
| Accepted: our reader waits for a count to end (A11-1135) | 1 | 18634 |

The answers are those of [the earlier run](two-readers-same-box-idle.md), joined by page and channel, since that run's table holds no words.

**Five are inferences, not proofs:**

* 18654 `focusContext`, 2 units: put down to guidepup's bare Control.
* 18111 `routeChange`, 2 units: guidepup's captures hold no time for keys, so that the words came late is not shown.
* 18170 `transcript` 49: new here. The page's rotating banner explains its other units, and this line was not traced by itself.

## What was not compared like for like

351 units were not asked of both readers in every capture. In 319 guidepup answered at least once, and as ours did. In 7 they differ in how often. 25 guidepup never reached before its time ran out:

* 23, on 18141, 18148, 18174, 18116, 18176, 18511 and 18705: read again by both readers with the link press alone. No page's answers were disjoint: of 29 pages read that way 22 gave the same and 7 overlapped.
* 2, on 18144: the typing step, read three more times by each. The six answers are the same, and in each nothing was typed.

These extra readings are not in the table above.

## Speed

Median seconds a page: guidepup 344, ours 186. Ours was slower on no page.

## Freezes and crashes

No freeze in the 387 captures of the final run, with the fix of nvda-speech-stream #49. Edge itself crashed under both readers since 28 December (exit code 0xc0000005 where it was seen), and its cause is not known.

## A correction

A11-1050's rule reads a page again with `maxMs: 480000` where guidepup's capture has no frame sweep. A box from worker 0.44.0 on refuses that field, so it was not used here.

**18129 and 18149 (A11-1178).** The reason given above for leaving them out, that the two readers began in different states of the page, is wrong. They were left out because the tool held a fixed list of them: their old committed records had failed, on a JavaScript alert and on a `beforeunload` dialog. Both record cleanly today. The same rule, over three or more captures of each reader taken for the two pages alone, finds 18129 alike (284 units) and 18149 with 344 units alike and 8 `not asked of both`: all in `routeChange`, which the clock skipped in each of guidepup's captures. No unit differs. So 18149 is `cut by the clock`, not `alike`. The tables above are of the 127 pages and stay as they are.
