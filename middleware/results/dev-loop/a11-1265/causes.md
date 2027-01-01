# A11-1265: what NVDA compares a list's first item with (1 January 2027)

NVDA compares the containers of the new position with those of what it last spoke in the document (`speech.py:1588`, `:1636-1645`, `:1992-1995`; NVDA 2026.3.2), not with where its caret stood. Before the first item of a list that is the line of Control+End. The five places of `batch-jan1b` therefore differ where the two readers' last lines differ.

| cause | places | ports | state |
|---|---|---|---|
| NVDA leaves a blank line after a node it renders again with all its text reused (`gecko_ia2.cpp:1310-1324`), and Foresay had none | 4 (`links` 0, `formFields` 0 of two pages) | 18120, 18124 | mended, step 1 |
| What only a scroll shows is left out of the walk back for one kind of forward walk alone | 1 (`graphics` 0) | 18513 | step 2 |
| A click listener added 50 ms after Foresay's first tree of the loaded page is not in the reading it keeps (`read_again.py` `keep_read_actions`); NVDA's buffer was made 3.6 s after the load. Not a landmark question | 1 (`formFields` 7) | 18104 | its own work |

18166 `formFields` 0, which the ticket does not list, has the first cause: its body takes a click.

## The made pages

Fleet job `fj-20270101T204103Z-17e7ce`, NVDA 2026.3.2, Edge 156, 1 pass. Control+End reads `blank` where boxes are added to the body and removed (the body with a click or without), where one is added and left, and inside a navigation that loses a part. It reads the footer's last line where nothing changes, and where the boxes go from a group with no name round the footer. Foresay says the same lists on all eight pages, and on four of them (`boxes`, `clicked`, `left`, `nav`) did not before.

The first job, `fj-20270101T203925Z-255bfd`, was cancelled: its boxes had no size, and Chromium gives such a box no place in its tree.
