# A11-1040: nameless radio buttons, and a dialog's buffer with no address

Every figure here is a DEVELOPMENT figure on SEEN pages (exam 8, A11-1031, whose published figure does not change), never the production figure. Counts, ports and causes only.

## Causes

Both are Foresay's. Neither is the copy's or the scorer's.

| Page | Misses in each build (exam 8's units) | What the units show | Cause |
|---|---|---|---|
| 19133 | 6, Tab stops 21 to 26 | NVDA says `1 of 6` to `6 of 6`, Foresay no place | The page's six radios have no `name`, and Foresay grouped only named ones. Chromium compares form, tree scope, type and name, with no exception for an empty name |
| 19110 | 6, links 0, 1, 2, 3, 6, 7 | Foresay says `same page`, NVDA does not | The links are in a dialog's buffer, whose root is the dialog and has no address |

The trees of the `main` reading below (160) show the same: 19133's tree holds six radio buttons, none with a `posInSet`; 19110's dialog holds links to the document's address while the tree is still rooted at the document, which the sweep replaces with the dialog.

19110 is not the frozen copy's address: on the same page NVDA and Foresay both say `same page` at Tab stops 1 and 21, outside the dialog. The markup (`href="#"`, radios with no `name`) and the NVDA and Chromium source lines were traced by the planning run; the worker read the units and did not read the markup again.

## Readings

19110 and 19133, both builds, on the agents host on 2026-12-27:

| Page | Exam 8 at `5b8ba230` (committed) | `main` at `888f72ae` | Branch at `70e32e41` |
|---|---|---|---|
| 19110 | 46 of 52 | 46 of 52 | 52 of 52 |
| 19133 | 131 of 137 | 131 of 137 | 137 of 137 |

The same six guard pages (18113, 18137, 18179, 18502, 18510, 18609) gained no miss, one reading each side.

The radio pages of the development set, against the last full pass (`owner-12`, at `ce16e1a4`, older than `main`, so a difference is not this change's alone):

* 18659: 190 of 190 before and after, both builds.
* 18180: 105 to 106 of 106 (160), 101 to 105 of 106 (159). No miss gained. The one unit left on 159 is Tab stop 0, a miss before too, now classed `one reading`.

Rule 2 alone on the development set: 18515, the one page of `owner-12` read from a dialog, replayed from a checkout of `main` with only `runtime/predictor/` of the branch: 16 of 16 before and after in both builds, its guard pages unchanged.

## What the snapshot cannot say

The plan keyed a radio's group on the nearest shadow root above it. A DOMSnapshot has no node for a shadow root: every node of a shadow tree carries `shadowRootType` and hangs on the host (read with Chromium 160.0.8195.19). So the scope is the first unmarked node above, the outermost host. Radios of shadow trees nested under one host are not told apart, and no capture request is added for them (the ticket's Decisions, 2026-12-27). A page that shows such trees would be a ticket of its own.
