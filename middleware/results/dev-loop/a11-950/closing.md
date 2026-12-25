# A11-950: NVDA's objects have their children everywhere

This replaces the paragraph "A change in the emulator" of [A11-891's note](../a11-891/alerts.md), which says the children are answered for the alert handler only. They are now answered everywhere, and a tab panel or ARIA dialog gets the `xml-roles` that take NVDA's `Dialog` class from it.

## The kept readings, replayed

The eight recordings of `pass-a845` (160.0.8195.19), each replayed with its sweeps by `main` (5a55396) and by this change, comparing every field but `ms` and `sweepMs`:

| Recording | Records | Differing from main |
|---|---|---|
| pages-000 | 2,919 | 0 |
| pages-001 | 2,929 | 0 |
| pages-002 | 2,830 | 0 |
| pages-003 | 2,880 | 0 |
| pages-004 | 2,744 | 0 |
| pages-005 | 2,939 | 0 |
| pages-006 | 2,934 | 0 |
| pages-007 | 1,734 | 0 |

No page's record differs, so no tab panel or ARIA dialog is described by its text on the ticket's 11 pages (18125, 18139, 18140, 18501, 18510, 18519, 18630, 18654, 18659, 18704, regex101).

## The control: children alone

The same comparison for `main` with only `isDescendantWindow` answered (no `xml-roles`), over the four recordings that hold the ticket's pages, so that a count of 0 above could have been otherwise:

| Recording | Differing from main | of which `repeatFocus` |
|---|---|---|
| pages-001 | 2 | 0 |
| pages-002 | 4 | 2 |
| pages-004 | 8 | 8 |
| pages-006 | 7 | 5 |

21 records, 15 of them a scored stop: the counts the ticket reports. There a tab panel is described by all its text (`Resident, property page, focused, FSD Benefits Portal ...`).

## Not checked by any record

No fleet record was found with the focus in a native `<dialog>` with no role, in a `role="alertdialog"` or on a `role="alert"`. Their description by their text rests on NVDA's and Chromium's source.
