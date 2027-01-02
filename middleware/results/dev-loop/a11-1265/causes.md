# A11-1265: what NVDA compares a list's first item with (1 January 2027)

NVDA compares the containers of the new position with those of what it last spoke in the document (`speech.py:1588`, `:1636-1645`, `:1992-1995`; NVDA 2026.3.2), not with where its caret stood. Before the first item of a list that is the line of Control+End. The five places of `batch-jan1b` therefore differ where the two readers' last lines differ.

| cause | places | ports | state |
|---|---|---|---|
| NVDA leaves a blank line after a node it renders again with all its text reused (`gecko_ia2.cpp:1310-1324`), and Foresay had none | 4 (`links` 0, `formFields` 0 of two pages) | 18120, 18124 | mended, step 1 |
| What only a scroll shows is left out of the walk back for one kind of forward walk alone | 1 (`graphics` 0) | 18513 | mended, step 2 |
| A click listener added 50 ms after Foresay's first tree of the loaded page is not in the reading it keeps (`read_again.py` `keep_read_actions`); NVDA's buffer was made 3.6 s after the load. Not a landmark question | 1 (`formFields` 7) | 18104 | its own work |

18166 `formFields` 0, which the ticket does not list, has the first cause: its body takes a click.

## The readings

Compute server, both builds (160.0.8195.19 and 159.0.8154.6 agree), the failing, guard and end-of-page pages, base `8accd455` against the change; the reading of the final code says the same.

| lists, of 3732 units | base | change |
|---|---|---|
| `scrollAsNvda` off | 3711 | 3712 |
| `scrollAsNvda` on | 3723 | 3729 |

No miss is new. With the option on, six are gone: `links` 0 and `formFields` 0 of 18120 and of 18124, `graphics` 0 of 18153 and `formFields` 0 of 18166. With it off, only 18166 `formFields` 0 is gone.

**18120 and 18124 with the option off** (the default) still miss their four places. That reading never scrolls the page (`usage.md`), and it is on a scroll that these pages add the boxes, so nothing makes the body be rendered again. The option exists for this.

A replay of 18153 under the option lost one link: its walk asks about the body where the recording had asked about another node, and gets no further trees. The live readings lose nothing there.

## The made pages

Fleet job `fj-20270101T204103Z-17e7ce`, NVDA 2026.3.2, Edge 156, 1 pass. Control+End reads `blank` where boxes are added to the body and removed (the body with a click or without), where one is added and left, and inside a navigation that loses a part. It reads the footer's last line where nothing changes, and where the boxes go from a group with no name round the footer. Foresay says the same lists on all eight pages, and on four of them (`boxes`, `clicked`, `left`, `nav`) did not before.

The first job, `fj-20270101T203925Z-255bfd`, was cancelled: its boxes had no size, and Chromium gives such a box no place in its tree.

## Step 2's readings

Compute server, both builds, 25 failing, guard and end-of-page pages, base `ab1f0781` (step 1 merged) against the change.

| places over the 25 pages, of 5462 units | base 160 / 159 | change 160 / 159 |
|---|---|---|
| `scrollAsNvda` off | 5438 / 5438 | 5438 / 5439 |
| `scrollAsNvda` on | 5455 / 5455 | 5455 / 5455 |

`graphics` 0 of 18513 is right in both builds, off and on, and `graphics` 0 of 18634 is right with the option on in 160 (159 says the landmark still, as both did). In 160 one Tab stop of 18634 reads another number of a count-up that the base's own readings also read at 8 and 9.

A made page with more graphics than the step plan's cap (`many.html`) was captured in fleet job `fj-20270102T020933Z-2fcb77`: the walk went on `fromTop` and the footer's picture has no landmark. On `icon.html` of the same shape NVDA says the landmark, because its last line is blank.
