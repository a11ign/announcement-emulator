# A11-1284, closing: the walk lands on its field as the box does

Every figure here is a development figure on seen pages, never the production figure, and fills no evidence field (ADR 0047). Counts, ports, causes and control names only.

## Causes

In pass `batch-jan2` (main `0521aeaf`) Foresay said "off screen" of the typed field of 18114 and of 18686, and NVDA did not. In both readings the field did stand outside the window: the walk had left the page in another state than the box does. Between its last Tab and NVDA+Tab the box (screenreader-worker `landOnControl`) presses Escape, Control+Home, `e`, NVDA+Space.

1. **No Control+Home** (18114). NVDA's `_set_selection` scrolls the caret into view (`source/browseMode.py:1973`), so the box searches from the document's top. The walk searched from where its last Tab left the page: it stopped at 141 px with the field under the window's top edge. #545 (A11-1235) brought it, by a reading on each side (`a11-1284-plan-before545`, `a11-1284-plan-at545`): the box's window moves the last Tab. #545 is right and stays. Why the scroll stopped at 141 and not at 0 is not established.
2. **The focus came too soon** (18686). The scroll to the field makes the page put content in above it, and the field moves down by 312 px. The walk focused in the same step. The box's worker holds NVDA+Space until the page is quiet (337 and 369 ms in the two captures), so its focus comes after the page has grown, and brings the field back (`_focusLastFocusableObject`, `browseMode.py:744-755`, called at `:791`).

## The rule

The walk's field step (`sample-suite/tests/corpus`) is Escape, Escape, NVDA's Control+Home, the scroll to the field, the worker's wait, the focus. The wait (`landing/landing.ts`, agreement runs only) looks 100 ms of page time after the scroll for a change or an image on its way. If there is one, it waits for 300 ms without one, 1 s at most (`page-caught-up.ts` `CATCH_UP_BOUNDS`, copied), and `test-field.json` says where the limit was reached. It then waits, 5 s at most, for the field to stand in one place, so that a smooth scroll ends before the focus. The first six readings below were made with that limit at 1 s, which under load cut a scroll of 5,000 px short in `a11-1123`'s smooth-box test (2 of 100 runs; 200 of 200 pass at 5 s). The limit differs only for a field still moving after 1 s. The last three read the code with 5 s (`394e4ae8`). The predictor is unchanged.

## Readings

`--only` readings on the compute server, both builds (Chromium 159.0.8154.6 and 160.0.8195.19).

| | base `2bde2dec` | change | units |
| --- | --- | --- | --- |
| 18114 | 326 | 327 | of 328; 328 with `scrollAsNvda` on |
| 18686 | 320 | 321 | of 321 |

The ten pages 18114, 18686, 18108, 18115, 18117, 18145, 18527, 18705, 18112 and 18688 were read twice with the change (`a11-1284-change-ten`, `a11-1284-final-ten`): no unit lost on any, and only the two `field` units above change (with `scrollAsNvda` on, also 18114's `formFields` 1).

The 29 pages (the 27 with an "off screen" in either side's words, and 18112 and 18688) were read once with each of two commits (`a11-1284-change-all`, `a11-1284-final-all`). The final code adds the wait for the field to come to rest.

@@ALL@@

## The final code (`394e4ae8`, 5 s)

| reading | against | result |
| --- | --- | --- |
| `a11-1284-head-ten` | `a11-1284-base-ten` | no unit lost; the two `field` units gained |
| `a11-1284-head-all` | `a11-1284-base-all` | no unit lost; 8031 of 8037 on both builds |
| `a11-1284-head-vs-jan2` | `batch-jan2` itself | one unit that agreed there misses: 18511 `formFields` 20 on 160 |

That one unit is the one above that comes and goes: `head-all`, of the same commit, has it on both builds, and the base code alone misses it in `a11-1284-base-18511`. No other miss of the 29 pages and 6 guards, with `scrollAsNvda` off or on, agreed in `batch-jan2`.

## Decisions

- The walk is mended, not `off_screen.py`: six pages have NVDA saying "off screen" of a typed field (18108, 18115, 18117, 18145, 18527, 18705).
- One Control+Home, though the box presses two: the second finds the caret at the start.
- The wait asks about the whole page, not the field's line, which a test cannot ask NVDA for. It can wait where the worker would not.
- The structure, large, paced and banner walks do not press Control+Home. Their agreement runs take the wait, which is in the shared `reachField`.

## Not checked

- The change touches the field step of every page with a field (101 in `batch-jan2`), and a ticket may not ask for a full pass. The next full pass should look at the `field` channel first. Field readings from before are not like for like.
- 18109 `field` 0, the other typed field missed in `batch-jan2`, has "off screen" in neither side's words and is left.
