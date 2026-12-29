# A11-1129: three rules of `off screen`

A11-1128's [causes](../a11-1128/causes.md) left three units of pass owner-16 where Foresay and the boxes differ on `off screen` for reasons of their own. All three agree now, in both builds. Counts and causes only (ADR 0047).

## The three units

| Unit | `main` (160 / 159) | Branch (160 / 159) | Rule |
| --- | --- | --- | --- |
| 18100 stop 1 | differs / differs | agrees / agrees | An empty box takes the boxes of its `::before` and `::after` (`ax_tree.cc:1006-1022`): the page's reading held neither |
| 18145 stop 0 | differs / differs | agrees / agrees | The element NVDA's own Tab goes on to is judged by the outermost box that scrolls it (`browseMode.py:2121`, `ax_tree.cc:1058-1100`) |
| 18626 stop 76 | differs / differs | agrees / agrees | The page is calmed once its load has settled, as `captureWithNvda` does (screenreader-worker `capture-core.ts`), not at the load |

## The reading

`dev_loop.sh --only 18100,18145,18626,18112,18115,18160,18179,18663 --before <owner-16>` with the guard pages, on `main` at c3272f48 and on the branch. 13 pages, both builds, 5,310 unit readings on each side.

Between `main` and the branch, 6 unit readings differ: the three units above in both builds. No unit is lost. No other prediction changed on any page, so rule 2 changed one unit on 18626 in each build (to agreeing) and none elsewhere.

Against owner-16, `main` already gains units on 18112 and 18663 from tickets merged since (A11-1123, A11-1128); they are not counted here.

## What was tried and dropped

The plan had rule 2 calm after the network went idle and after the scroll pass. A box does that only in a capture of a frozen page (`frozenPage`): 4 of owner-16's 258 records. Every other box calms as soon as its load has settled. Read the planned way, 18112 lost 2 link units in 3 of 4 build readings (two links changed places), and `main` in none of 4. Calmed after the settle alone, it loses none.

The four records of owner-16 that were made with `frozenPage`, all in the `frozen-pages-1920x1080-nvda-2026-3-2` round:

* `capture-host-18115-f5f9b956.f1.json`
* `capture-host-18115-f5f9b956.f2.json`
* `capture-host-18149-94bd9ee5.f1.json`
* `capture-host-18149-94bd9ee5.f2.json`

On 18115 and 18149 the box calms after its scroll pass and the walk calms before its own, so **a difference on these four records that comes of that is not Foresay's**. It is as it was before this ticket. 18115 was read here and agrees on every unit; 18149 was not read.

## A note on an older record

[a11-1082/source.md](../a11-1082/source.md) says that Foresay's walk calms the page "the same way" as the fleet. That held for what is done, not for when, until this ticket. That record is left as it is.

## What a review of the change found

An independent read of the first three commits found three faults, each fixed with a test: a `::before` was assumed on replaced elements, which draw none; a `fixed` box was taken to be held by any positioned box above it; and a focus style of `overflow-wrap` dropped a reading. Testing the second showed an older one: a `fixed` box inside a transformed box was measured from the window (`page_dom.py` `_offset_container`), which a commit of its own fixes.
